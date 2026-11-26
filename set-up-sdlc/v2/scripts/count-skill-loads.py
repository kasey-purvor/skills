import json, os, re, sys, collections, glob
roots = sys.argv[2:]
since = sys.argv[1]
SK = re.compile(r'(?:\.claude|\.agents|\.claude-work|\.claude-freelance)/skills/([A-Za-z0-9_-]+)/([A-Za-z0-9_./-]*)')
CMD = re.compile(r'<command-name>/?([A-Za-z0-9_:-]+)</command-name>')
tool = collections.Counter(); toolsess = collections.defaultdict(set)
read = collections.Counter(); readsess = collections.defaultdict(set)
readfile = collections.Counter()
slash = collections.Counter()
sub_tool = collections.Counter(); sub_read = collections.Counter()
nfiles = 0; nmain = 0; nsub = 0
agenttypes = collections.Counter(); named = collections.Counter()
for root in roots:
    for path in glob.glob(os.path.join(root, '**', '*.jsonl'), recursive=True):
        try:
            if os.path.getmtime(path) < __import__('datetime').datetime.fromisoformat(since).timestamp(): continue
        except OSError: continue
        nfiles += 1
        is_sub = '/subagents/' in path
        if is_sub: nsub += 1
        else: nmain += 1
        sid = path
        try:
            fh = open(path, encoding='utf-8', errors='replace')
        except OSError: continue
        for line in fh:
            if '"tool_use"' not in line and '<command-name>' not in line: continue
            try: rec = json.loads(line)
            except ValueError: continue
            if rec.get("type") not in ("assistant","user"): continue
            ts = rec.get("timestamp") or ""
            if ts and ts[:10] < since: continue
            msg = rec.get('message') or {}
            content = msg.get('content')
            if isinstance(content, str):
                if rec.get('type') == 'user':
                    for m in CMD.findall(content): slash[m] += 1
                continue
            if not isinstance(content, list): continue
            for part in content:
                if not isinstance(part, dict): continue
                if part.get('type') == 'text' and rec.get('type') == 'user':
                    for m in CMD.findall(part.get('text') or ''): slash[m] += 1
                if part.get('type') != 'tool_use': continue
                name = part.get('name'); inp = part.get('input') or {}
                if name == 'Skill':
                    s = str(inp.get('skill') or inp.get('command') or '')
                    tool[s] += 1; toolsess[s].add(sid)
                    if is_sub: sub_tool[s] += 1
                elif name in ('Agent', 'Task'):
                    agenttypes[str(inp.get('subagent_type') or '(default)')] += 1
                    named['named' if inp.get('name') else 'unnamed'] += 1
                elif name in ('Read', 'Bash'):
                    text = str(inp.get('file_path') or inp.get('command') or '')
                    seen = set()
                    for s, f in SK.findall(text):
                        if name == 'Bash' and not re.search(r'\b(cat|head|tail|sed|less|python3?)\b', text): continue
                        if (s, f) in seen: continue
                        seen.add((s, f))
                        read[s] += 1; readsess[s].add(sid); readfile[s + '/' + f] += 1
                        if is_sub: sub_read[s] += 1
print(f'files since {since}: {nfiles} (main {nmain}, subagent {nsub})')
print('agent spawns by type:', dict(agenttypes.most_common(12)), dict(named))
print('\nSKILL                                   SkillTool(calls/files, sub)   FileReads(calls/files, sub)')
for s in sorted(set(tool) | set(read), key=lambda s: -(tool[s] + read[s])):
    print(f'{s:40s} {tool[s]:4d}/{len(toolsess[s]):3d} sub {sub_tool[s]:4d}      {read[s]:4d}/{len(readsess[s]):3d} sub {sub_read[s]:4d}')
print('\nslash commands typed:', dict(slash.most_common(40)))
print('\ntop files read:')
for f, n in readfile.most_common(70): print(f'  {n:4d} {f}')
