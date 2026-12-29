"""Match explicitly supplied deployment hosts to recorded renewals. No network or project discovery."""
import argparse
import csv
import io
import json
import os
import re
import stat
import sys
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES = 2_000_000
MAX_ROWS = 5000
MAX_SITES = 200
COLS = {
    'domain': {'domain', 'name', 'domainname'},
    'expiry': {'expiry', 'expires', 'expirationdate', 'expirydate', 'expireson', 'expiresat', 'expiration'},
    'status': {'status', 'lifecyclestatus', 'domainstatus', 'registrationstatus', 'state'},
    'renew': {'autorenew', 'autorenewal', 'autorenewenabled', 'autorenewstatus'},
    'registrar': {'registrar', 'registrarname'},
    'premium': {'premium', 'ispremium'},
}
# The only strings except normalized hosts, dates and fixed flags that can leave the parser.
REGISTRARS = {'namecheap': 'Namecheap', 'cloudflare': 'Cloudflare', 'porkbun': 'Porkbun',
              'godaddy': 'GoDaddy', 'dynadot': 'Dynadot', 'vercel': 'Vercel',
              'namesilo': 'NameSilo', 'spaceship': 'Spaceship', 'gandi': 'Gandi', 'manual': 'Manual'}


class InputError(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise InputError(reason)


def read(path):
    src = Path(path)
    require(not src.is_symlink() and stat.S_ISREG(src.stat().st_mode), 'Use a regular local file.')
    with src.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    require(0 < len(data) <= MAX_BYTES, 'Input must contain 1 byte to 2 MB.')
    return data.decode('utf-8-sig')


def host(value):
    require(isinstance(value, str), 'Expected a hostname.')
    name = value.strip().lower().removesuffix('.')
    # Reject lossy IDNA conversions. Ask for the registrar A-label in these cases.
    ascii_name = name.encode('idna').decode('ascii')
    if not name.isascii():
        require(ascii_name.encode('ascii').decode('idna') == name, 'Use the ASCII domain from your registrar.')
    labels = ascii_name.split('.')
    require(len(ascii_name) <= 253 and len(labels) > 1 and not labels[-1].isdigit()
            and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label) for label in labels),
            'Invalid hostname. Use a full domain with no URL, port, wildcard or path.')
    return ascii_name


def expiry(raw, order):
    if not raw:
        return None
    require(isinstance(raw, str), 'Expected an expiry date.')
    text = raw.strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
        return date.fromisoformat(text)
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)?', text):
        moment = datetime.fromisoformat(text.replace('Z', '+00:00'))
        return moment.astimezone(timezone.utc).date() if moment.tzinfo else moment.date()
    fields = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', text)
    if fields:
        a, b, year = map(int, fields.groups())
        if not order and min(a, b) <= 12 and a != b and max(a, b) <= 12:
            raise InputError('Ambiguous expiry. Specify --date-order mdy or dmy from the original export.')
        month_first = order == 'mdy' if order else b > 12 or a == b
        return date(year, a, b) if month_first else date(year, b, a)
    for fmt in ('%b %d, %Y', '%B %d, %Y', '%Y/%m/%d'):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    raise InputError('Use YYYY-MM-DD dates or an export with a supported date format.')


def flag(value):
    if value is None:
        return None
    v = str(value).strip().lower()
    if v in ('yes', '1', 'true', 'on', 'enabled'):
        return True
    if v in ('no', '0', 'false', 'off', 'disabled'):
        return False
    require(v in ('', '-', 'unknown', 'n/a'), 'Unknown yes/no value in the export.')
    return None


@dataclass(frozen=True)
class Registration:
    domain: str
    end: date | None
    registrar: str
    status: str
    renew: bool | None
    premium: bool | None


def registration(row, order):
    status = str(row.get('status') or '').strip().lower()
    if status in ('registered', 'active', 'current', 'ok'):
        status = 'active'
    elif status in ('grace', 'grace1', 'grace period', 'expired', 'redemption', 'redemption period'):
        status = 'lapsed'
    elif status in ('disabled', 'inactive', 'suspended', 'pending delete', 'creating', 'on hold', 'missing', 'archived'):
        status = 'inactive'
    else:
        status = 'unknown'
    label = str(row.get('registrar') or '').lower().strip()
    return Registration(host(row.get('domain')), expiry(row.get('expiry'), order),
                        REGISTRARS.get(label, 'Manual'), status, flag(row.get('renew')), flag(row.get('premium')))


def csv_rows(raw, order):
    # One delimiter for a whole export. A quoted comma in a date or unused column is data.
    header = raw.splitlines()[0]
    delimiter = max([',', '\t', ';'], key=header.count)
    reader = csv.reader(io.StringIO(raw, newline=''), delimiter=delimiter, strict=True)
    keys = [re.sub('[^a-z0-9]', '', cell.lower()) for cell in next(reader)]
    indices = {}
    for key, aliases in COLS.items():
        hits = [i for i, field in enumerate(keys) if field in aliases]
        require(len(hits) <= 1, 'The export contains duplicate columns. Keep one column per field.')
        if hits:
            indices[key] = hits[0]
    require('domain' in indices and 'expiry' in indices, 'Use an export with domain and expiry headers.')
    require(not set(keys).intersection({'password', 'apikey', 'token', 'secret', 'transfercode', 'authcode', 'eppcode'}),
            'Remove credential and transfer columns from the export first.')
    for cells in reader:
        if not cells or not any(c.strip() for c in cells):
            continue
        require(len(cells) == len(keys), 'CSV row width differs from its header.')
        yield registration({key: cells[i].strip() for key, i in indices.items()}, order)


def namecheap_pages(raw):
    data = json.loads(raw)
    pages = data if isinstance(data, list) else [data]
    require(0 < len(pages) <= 50, 'Supply 1–50 ordered domain-list pages.')
    seen, total = set(), None
    for page in pages:
        require(isinstance(page, dict) and isinstance(page.get('items'), list)
                and type(page.get('total')) is int, 'Expected Namecheap list results with items and total.')
        if total is None:
            total = page['total']
        require(page['total'] == total and 0 < total <= MAX_ROWS and 0 < len(page['items']) <= 100,
                'The pages disagree or exceed the list limit.')
        for item in page['items']:
            require(isinstance(item, dict), 'Expected a domain-list item.')
            name = host(item.get('name'))
            require(name not in seen, 'Overlapping Namecheap pages. Export a fresh complete set.')
            seen.add(name)
            yield registration(dict(domain=name, registrar='Namecheap', status=item.get('lifecycleStatus'),
                                    expiry=item.get('expirationDate'), renew=item.get('autoRenew'),
                                    premium=item.get('isPremium')), None)
    require(len(seen) == total, 'Incomplete Namecheap export. Collect all list pages first.')


def inventory(paths, order):
    entries = {}
    count = 0
    require(len(paths) <= 20, 'Use at most 20 exports at a time.')
    for i, path in enumerate(paths, 1):
        raw = read(path).lstrip()
        require(raw, 'An inventory is empty.')
        rows = namecheap_pages(raw) if raw.startswith(('{', '[')) else csv_rows(raw, order)
        before = count
        for reg in rows:
            count += 1
            require(count <= MAX_ROWS, 'Use at most 5,000 rows per check.')
            entries.setdefault(reg.domain, {}).setdefault(reg, set()).add(i)
        require(count > before, 'An export has no registrations.')
    return entries


def deployed(args):
    names = [host(v) for v in args.site]
    for path in args.cname:
        lines = read(path).strip().splitlines()
        require(len(lines) == 1, 'A Pages CNAME file must have a single hostname.')
        names.append(host(lines[0]))
    for path in args.package:
        package = json.loads(read(path))
        url = package.get('homepage') if isinstance(package, dict) else None
        require(isinstance(url, str) and not re.search(r'[\s\\]', url), 'Expected a homepage URL.')
        parsed = urlsplit(url)
        require(parsed.scheme in ('https', 'http') and parsed.hostname and parsed.username is None
                and parsed.password is None and parsed.port in (None, 80, 443),
                'Use a package homepage with a public HTTP(S) hostname.')
        names.append(host(parsed.hostname))
    require(len(names) <= MAX_SITES, 'Use at most 200 deployment hosts.')
    return list(dict.fromkeys(names))


def differences(variants):
    return [field for attr, field in [('registrar', 'registrar'), ('end', 'expiry'), ('status', 'status'),
                                      ('renew', 'auto-renew'), ('premium', 'premium')]
            if len({getattr(r, attr) for r in variants}) > 1]


def check(site, entries, today, within, show):
    labels = site.split('.')
    matches = ['.'.join(labels[i:]) for i in range(len(labels) - 1) if '.'.join(labels[i:]) in entries]
    row = {'site': site} if show else {}
    if not matches:
        return dict(row, outcome='no_record')
    # A name found in the supplied inventory is evidence of a record, never proof of ownership.
    if len(matches) != 1:
        return dict(row, outcome='ambiguous_parent')
    name = matches[0]
    variants = entries[name]
    row['sources'] = sorted(set.union(*variants.values()))
    row['match'] = 'exact' if name == site else 'parent'
    if show:
        row['registration'] = name
    if len(variants) != 1:
        return dict(row, outcome='conflict', fields=differences(variants))
    record = next(iter(variants))
    days = (record.end - today).days if record.end else None
    if record.status in ('inactive', 'lapsed'):
        result = record.status
    elif days is None:
        result = 'unknown_expiry'
    elif days < 0:
        result = 'past_expiry'
    elif days <= within:
        result = 'due'
    elif record.status == 'unknown':
        result = 'check_status'
    else:
        result = 'outside_window'
    return dict(row, outcome=result, days=days, expires=record.end.isoformat() if record.end else None,
                status=record.status, auto_renew=record.renew, premium=record.premium)


def export(entries, path):
    # Never overwrite. Strip source-specific metadata and preserve blanks for missing values.
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(('Domain', 'Registrar', 'Expiry', 'AutoRenew', 'Status', 'Premium'))
    boolean = {True: 'Yes', False: 'No', None: ''}
    for name, variants in sorted(entries.items()):
        item = next(iter(variants))
        # Unknown and non-current registrations stay on hold. This CSV grants no ownership.
        status = {'active': 'Active', 'lapsed': 'Expired'}.get(item.status, 'Inactive')
        writer.writerow((name, item.registrar, item.end or '', boolean[item.renew], status, boolean[item.premium]))
    data = out.getvalue().encode()
    require(len(data) <= 480000, 'The upload exceeds 480 KB. Export smaller batches.')
    dest = Path(path)
    require(dest.suffix.lower() == '.csv', 'Choose a new .csv file.')
    with open(dest, 'xb', opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        f.write(data)


def run(args):
    require(0 <= args.within <= 3660, 'Choose a window between 0 and 3,660 days.')
    sites = deployed(args)
    require(sites or args.import_csv, 'Specify --site, --cname, --package or --import-csv.')
    entries = inventory(args.inventory, args.date_order)
    today = date.fromisoformat(args.as_of) if args.as_of else datetime.now(timezone.utc).date()
    report = [dict(index=i, **check(site, entries, today, args.within, args.show_names))
              for i, site in enumerate(sites, 1)]
    issues = []
    if args.import_csv:
        for name, variants in entries.items():
            if len(variants) > 1:
                item = dict(sources=sorted(set.union(*variants.values())), fields=differences(variants))
                if args.show_names:
                    item['registration'] = name
                issues.append(item)
        if not issues:
            export(entries, args.import_csv)
    attention = sum(r['outcome'] != 'outside_window' for r in report)
    counts = dict(as_of=str(today), window_days=args.within, reviewed=len(report), attention=attention)
    if args.import_csv:
        counts['exported'] = 0 if issues else len(entries)
        counts['conflicts'] = issues
    if args.json:
        print(json.dumps(dict(counts, checks=report), ensure_ascii=True))
    else:
        print(f"{today} UTC, {args.within}-day window. {attention} of {len(report)} sites need review.")
        for row in report:
            label = row.get('site', '#' + str(row['index']))
            facts = [row['outcome']]
            if 'match' in row:
                facts.extend([row['match'], 'inventory ' + ','.join(map(str, row['sources']))])
            if 'fields' in row:
                facts.append('different ' + ', '.join(row['fields']))
            if row.get('expires'):
                facts.append(f"{row['expires']} ({row['days']:+d} days)")
            if 'auto_renew' in row:
                facts.append('auto-renew ' + {True: 'on', False: 'off', None: 'unknown'}[row['auto_renew']])
            if row.get('premium'):
                facts.append('check premium fee')
            print(label + '  ' + ' | '.join(facts))
        if issues:
            for conflict in issues:
                print(conflict.get('registration', 'Conflict') + '  ' + ', '.join(conflict['fields'])
                      + ' differ in inventories ' + ','.join(map(str, conflict['sources'])))
        elif args.import_csv:
            print(f"Exported {len(entries)} records locally. Unconfirmed statuses are marked inactive.")
    if issues:
        print('No export written. Resolve conflicting duplicate records first.', file=sys.stderr)
        return 2
    return 1 if attention else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--inventory', metavar='FILE', action='append', required=True,
                        help='local registrar CSV or complete Namecheap list JSON, repeatable')
    parser.add_argument('--site', metavar='HOST', action='append', default=[])
    parser.add_argument('--cname', metavar='FILE', action='append', default=[], help='GitHub Pages CNAME file')
    parser.add_argument('--package', metavar='FILE', action='append', default=[], help='package.json homepage')
    parser.add_argument('--as-of', metavar='YYYY-MM-DD', help='default is today in UTC')
    parser.add_argument('--within', type=int, default=30, help='inclusive forward window in days')
    parser.add_argument('--date-order', choices=['dmy', 'mdy'], help='for numeric dates with slashes')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--show-names', action='store_true', help='include only the checked sites and matched registrations')
    parser.add_argument('--import-csv', metavar='NEW_FILE', help='create a private CSV for all supplied registrations')
    try:
        sys.exit(run(parser.parse_args()))
    except InputError as exc:
        print(str(exc), file=sys.stderr)
    except FileExistsError:
        print('Choose a new file. No records were overwritten.', file=sys.stderr)
    except (ValueError, OSError, csv.Error, UnicodeError, RecursionError, OverflowError):
        print('Unreadable input. Check access, UTF-8, CSV or JSON format, hostname and calendar dates.', file=sys.stderr)
    sys.exit(2)
