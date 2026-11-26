# Human messages that answer the agent's points by number, or answer a list plainly, and
# whether the points they answer lie beyond the 900th character of the agent's text block.
import glob, importlib.util, json, os, re

SCRIPT = "/home/kasey/.claude/skills/session-wrap-up/scripts/extract-session.py"
FOLDER = "/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/"
LIMIT = 900
HERE = os.path.dirname(os.path.abspath(__file__))

spec = importlib.util.spec_from_file_location("extract_session", SCRIPT)
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)
ex.ASSIST_MAX = 10**9

WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
         "eight": "8", "nine": "9", "ten": "10", "first": "1", "second": "2", "third": "3", "fourth": "4"}
W = "|".join(WORDS)
# an item in the agent's text: "1.", "**2. Title**", "### 3 —", "- **Q4**:", "**Job 1:**", "Option A:", "| 5 |"
ITEM = re.compile(r"(?m)^[ \t>]*(?:[-*+][ \t]+)?(?:#{1,4}[ \t]+)?(?:\*\*|__)?(?:Q|Job |Option |Question |Step |Point |Item |Change |Finding )?"
                  r"(\d{1,2}|[A-H])((?:,[ \t]*\d{1,2})*(?:[ \t]+and[ \t]+\d{1,2})?)(?:\*\*)?[ \t]*[\.\):,—–-](?:\*\*)?[ \t]*\S"
                  r"|^\|[ \t]*\*{0,2}(?:Q|Option )?(\d{1,2}|[A-H])\*{0,2}[ \t]*[\.\)]?[ \t]*(?:\||\S)")
# the human referring to a point: a line or sentence that starts with its number, or "point two", "option A", "q5"
REF_START = re.compile(r"(?m)(?:^|[.!?][ \t]+)[ \t]*(?:q|Q|#)?(?:(\d{1,2})(?=[ \t]*[\.\):,\-–—]?[ \t]+[A-Za-z?])|([A-Ha-h])(?=[\.\):\-][ \t]))")
REF_LETTER0 = re.compile(r"^[ \t]*([b-h])[ \t]+[a-zA-Z]")
REF_PICK = re.compile(r"(?i)\b(?:think|pick|go with|choose|take)[ \t]+([a-h]|\d{1,2})(?=[ \t]*[-–—,.:)]|[ \t]+is\b)")
REF_WORD = re.compile(rf"(?i)\b(?:point|number|option|item|question|q|#)[ \t]*#?(\d{{1,2}}|[A-H]\b|{W})\b")
REF_SPOKEN = re.compile(rf"(?im)(?:^|[.!?][ \t]+)(?:let's do |do |yes,? do )?({W})(?:[ \t]+and[ \t]+({W}))?[,.]?[ \t]+")
PLAIN = re.compile(r"(?i)\b(yes to (?:all|both|each|everything)|all (?:yes|good|fine|approved|of them)|"
                   r"agree(?:d)? (?:with|to) all|approve all|both of them|yes to both|"
                   r"go with (?:the )?(?:first|second|third|recommend)|your recommendations?|as recommended|"
                   r"all your recommendations|yes,? (?:do|go ahead with) all)\b")
SYNTHETIC = ("You are running a harness check", "[pasted content] You are running a harness check",
             "Do not use any tool. Reply with one line")


def label(s):
    s = s.lower()
    return WORDS.get(s, s.upper() if s.isalpha() else s)


def items(block):
    out = []
    for m in ITEM.finditer(block):
        if m.group(1):
            labs = [m.group(1)] + re.findall(r"\d{1,2}", m.group(2) or "")
        else:
            labs = [m.group(3)]
        for lab in labs:
            out.append((m.start(), lab))
    return out


def refs(text):
    found = []
    for m in REF_START.finditer(text):
        found.append(label(m.group(1) or m.group(2)))
    m = REF_LETTER0.match(text)
    if m:
        found.append(label(m.group(1)))
    for m in REF_WORD.finditer(text):
        found.append(label(m.group(1)))
    for m in REF_PICK.finditer(text):
        found.append(label(m.group(1)))
    for m in REF_SPOKEN.finditer(text):
        found += [label(g) for g in m.groups() if g]
    return found


rows, seen = [], set()
for path in sorted(glob.glob(FOLDER + "*.jsonl")):
    sid = os.path.basename(path)[:8]
    turns, meta = ex.parse_claude(path)
    claude_idx = [i for i, (r, _, _) in enumerate(turns) if r == "CLAUDE"]
    final_i = claude_idx[-1] if claude_idx else None
    users = [i for i, (r, _, _) in enumerate(turns) if r.startswith("USER")]
    for k, i in enumerate(users):
        text = turns[i][1]
        if text.lstrip().startswith(SYNTHETIC):
            continue
        rs = refs(text)
        plain = bool(PLAIN.search(text)) or bool(re.match(r"(?i)^\s*(?:your )?recs?\b.{0,20}$", text))
        if not rs and not plain:
            continue
        if text.startswith("[Request interrupted"):
            continue
        key = (sid, ex.norm(text)[:300])
        if key in seen:
            continue
        seen.add(key)
        # the agent's text before this message, up to three human messages back
        between, back = [], k
        while back >= 0 and back >= k - 3:
            lo = users[back - 1] if back > 0 else -1
            between = [j for j in range(lo + 1, users[back]) if turns[j][0] == "CLAUDE"] + between
            back -= 1
            if between and (not rs or any(set(rs) & {lab for _, lab in items(turns[j][1])} for j in between)):
                break
        # the latest block holding the most of the labels referred to; else the last with two items
        hit, best = None, 0
        for j in reversed(between):
            its = items(turns[j][1])
            n = len(set(rs) & {lab for _, lab in its})
            if n > best:
                hit, best = (j, its), n
        if not hit:
            for j in reversed(between):
                its = items(turns[j][1])
                if len({lab for _, lab in its}) >= 2:
                    hit = (j, its)
                    break
        row = {"sid": sid, "ts": ex.stamp(turns[i][2]), "refs": rs, "plain": plain,
               "human": ex.oneline(text)[:100], "hlen": len(text)}
        if not hit:
            row["verdict"] = "no list in reply"
            row["blens"] = [len(turns[j][1]) for j in between]
            rows.append(row)
            continue
        j, its = hit
        block = turns[j][1]
        labs = {}
        for pos, lab in its:
            labs[lab] = pos
        # every place each label appears in the reply, and whether the cut extract shows it
        where = {}
        for jj in between:
            bl = turns[jj][1]
            whole = len(bl) <= LIMIT or jj == final_i
            for pos, lab in items(bl):
                where.setdefault(lab, []).append(whole or pos < LIMIT)
        wanted = [r for r in dict.fromkeys(rs) if r in where]
        if wanted:
            hidden = [r for r in wanted if not any(where[r])]
            shown = [r for r in wanted if any(where[r])]
            cut = True
        else:  # a plain answer: the list in the last block with items
            cut = len(block) > LIMIT and j != final_i
            hidden = [lab for lab, p in labs.items() if cut and p >= LIMIT]
            shown = [lab for lab in labs if lab not in hidden]
        if not hidden:
            verdict = "visible"
        elif not shown:
            verdict = "WHOLLY beyond"
        else:
            verdict = "PARTLY beyond"
        row.update({"blen": len(block), "items": sorted(labs.items(), key=lambda x: x[1]), "matched": wanted,
                    "hidden": hidden, "verdict": verdict, "final": j == final_i,
                    "lastbefore": any(j == max([c for c in range(users[q - 1] + 1 if q else 0, users[q]) if turns[c][0] == "CLAUDE"] or [-1]) for q in range(len(users))),
                    "seq": [(len(turns[jj][1]), jj == j) for jj in between]})
        rows.append(row)

json.dump(rows, open(HERE + "/answers2.json", "w"), indent=1)
for r in rows:
    if "blen" in r:
        it = " ".join(f"{a}@{p}" for a, p in r["items"])
        print(f"{r['sid']} {r['ts']} refs={','.join(r['refs'])} plain={int(r['plain'])} blen={r['blen']} "
              f"[{it}] matched={','.join(r['matched'])} hidden={','.join(r['hidden'])} => {r['verdict']} | {r['human'][:70]}")
    else:
        print(f"{r['sid']} {r['ts']} refs={','.join(r['refs'])} plain={int(r['plain'])} blens={r['blens']} "
              f"=> {r['verdict']} | {r['human'][:70]}")

import collections
real = collections.Counter()
for path in sorted(glob.glob(FOLDER + "*.jsonl")):
    t, _ = ex.parse_claude(path)
    real[os.path.basename(path)[:8]] = sum(1 for r, x, _ in t if r.startswith("USER") and not x.lstrip().startswith(SYNTHETIC)
                                           and not x.startswith("[Request interrupted"))
print("human messages per session (not harness checks, not interrupts):", dict(real), sum(real.values()))
print(collections.Counter(r["verdict"] for r in rows))
