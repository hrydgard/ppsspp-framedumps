#!/usr/bin/env python3
# Files a new dump: moves it to dumps/ under its full name, copies its PSP references to ref/, and appends
# its entry to manifest.json. The dump version and game ID come from the dump's header.
#
#   python3 tools/add_dump.py new/ULES01595_0002.ppdmp "PES 2014 match near the ball" --refs /tmp/shots \
#       --origin "recorded in-game, a match close to the ball"
#   python3 tools/add_dump.py new/ULUS10064_0001.ppdmp "OutRun 2006 missing water" --issue 11928 --refs /tmp/shots
#
# --refs is the --out directory of pspautotests' utils/ppdmp-playback/run.py, holding <ppsspp name>-psp.png
# and -psp-depth.bin. Without it, or when they're missing, the entry says there's no reference.
import argparse, json, os, re, shutil, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def read_header(path):
    if not os.path.isfile(path):
        sys.exit('%s not found' % path)
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'PPSSPPGE':
        sys.exit('%s is not a frame dump' % path)
    version = struct.unpack('<I', head[8:12])[0]
    game_id = head[12:21].split(b'\0')[0].decode('ascii') if version >= 4 else ''
    return version, game_id or None

def main():
    p = argparse.ArgumentParser(description='Add a frame dump to the set.')
    p.add_argument('dump', help='the .ppdmp, named as PPSSPP named it (GAMEID_NNNN.ppdmp)')
    p.add_argument('description', help='short ASCII description, the game title first')
    p.add_argument('--issue', type=int, help='the GitHub issue it came from')
    p.add_argument('--origin', help='where it was recorded (recorded dumps)')
    p.add_argument('--refs', help='directory with NAME-psp.png and NAME-psp-depth.bin from ppdmp-playback/run.py')
    p.add_argument('--note', action='append', default=[], help='a note for the manifest entry (repeatable)')
    p.add_argument('--copy', action='store_true', help='copy the dump instead of moving it')
    args = p.parse_args()

    ppsspp_name = os.path.splitext(os.path.basename(args.dump))[0]
    if not re.fullmatch(r'[A-Z]{4}\d{5}_\d{4}', ppsspp_name):
        sys.exit('Expected a name like ULES01595_0002.ppdmp, got %s' % os.path.basename(args.dump))
    if not re.fullmatch(r'[ -~]+', args.description) or re.search(r'["\'`$\\/:*?<>|]', args.description):
        sys.exit('Keep the description ASCII, without quotes or characters that trip up shells and file systems')
    version, game_id = read_header(args.dump)
    if game_id and game_id != ppsspp_name[:9]:
        sys.exit('The header says %s, the file name %s' % (game_id, ppsspp_name[:9]))

    name = ('%d ' % args.issue if args.issue else '') + ppsspp_name + ' ' + args.description
    dest = os.path.join(ROOT, 'dumps', name + '.ppdmp')
    manifest_path = os.path.join(ROOT, 'manifest.json')
    raw = open(manifest_path, 'rb').read()
    manifest = json.loads(raw)
    if os.path.exists(dest) or any(e['name'] == name for e in manifest):
        sys.exit('%s is already in the set' % name)
    if any(e['ppssppName'] == ppsspp_name and e['issue'] == args.issue for e in manifest):
        sys.exit('%s is already used%s; pick another _NNNN' % (ppsspp_name, ' for issue %d' % args.issue if args.issue else ''))

    refs = {}
    if args.refs:
        for suffix in ('-psp.png', '-psp-depth.bin'):
            src = os.path.join(args.refs, ppsspp_name + suffix)
            if os.path.exists(src):
                refs[suffix] = src
    if not refs:
        print('No PSP references for %s' % name)

    entry = {
        'name': name,
        'source': 'issue' if args.issue else 'recorded',
        'issue': args.issue,
        'ppssppName': ppsspp_name,
    }
    if args.origin:
        entry['origin'] = args.origin
    entry.update({
        'gameId': game_id or ppsspp_name[:9],
        'gameIdSource': 'header' if game_id else 'file name',
        'dumpVersion': version,
        'pspReference': '-psp.png' in refs,
        'pspDepth': '-psp-depth.bin' in refs,
        'notes': args.note,
    })

    # Append as text in the file's own layout (indent 1, its line endings), so no other line changes.
    nl = b'\r\n' if raw.count(b'\r\n') == raw.count(b'\n') else b'\n'
    tail = nl + b']'
    if not raw.endswith(nl + b' }' + tail):
        sys.exit('manifest.json does not end the way this script expects')
    text = json.dumps(entry, indent=1, ensure_ascii=False)
    text = '\n'.join(' ' + line for line in text.split('\n'))
    new = raw[:-len(tail)] + b',' + nl + text.replace('\n', nl.decode()).encode('utf-8') + tail
    if json.loads(new) != manifest + [entry]:
        sys.exit('Appending to manifest.json went wrong; nothing was changed')

    (shutil.copyfile if args.copy else shutil.move)(args.dump, dest)
    for suffix, src in refs.items():
        shutil.copyfile(src, os.path.join(ROOT, 'ref', name + suffix))
    with open(manifest_path, 'wb') as f:
        f.write(new)
    print('Added %s (version %d, %s)' % (name, version, ', '.join(s[1:] for s in refs) or 'no references'))

if __name__ == '__main__':
    main()
