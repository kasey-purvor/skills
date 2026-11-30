# Find human messages that answer a list in the agent's reply before them, and say whether
# that list lies beyond the 900th character of the agent's text block (so the extract hides it).
import glob, importlib.util, json, os, re, sys

SCRIPT = "/home/kasey/.claude/skills/session-wrap-up/scripts/extract-session.py"
FOLDER = "/home/kasey/.claude-work/projects/-home-kasey-dev-wsl-Cloud-assist-Org-assist/"
LIMIT = 900

spec = importlib.util.spec_from_file_location("extract_session", SCRIPT)
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)
ex.ASSIST_MAX = 10**9

# an item of a numbered or lettered list, or a numbered table row, at the start of a line
ITEM = re.compile(r"(?m)^[ \t>]*(?:[-*][ \t]+)?(?:\*\*|__)?(?:#|Q|Option |Question |Step )?"
                  r"(\d{1,2}|[A-H])(?:\*\*)?[\.\):](?:\*\*)?[ \t]+\S"
                  r"|^\|[ \t]*\*{0,2}(\d{1,2})\*{0,2}[ \t]*\|")
# a human line that answers by number: "1 yes", "1. no", "2) give me", "3: ok", "1 - fine", "#2"
NUM_LINE = re.compile(r"(?m)^[ \t]*(?:#|Q|q)?(\d{1,2}|[A-Ha-h])[ \t]*[\.\):\-–—,]?[ \t]+\S")
NUM_INLINE = re.compile(r"(?i)\b(?:option|number|no\.|point|item|question|q|#|for|on|re|go with|pick|choose|take)"
                        r"[ \t]*#?(\d{1,2}|[A-H])\b(?![\d%:.]\d)")
NUM_PAIRS = re.compile(r"(?i)(?:^|[\s,;(])(\d{1,2})[\.\):]?[ \t]+(?:yes|no|ok|okay|fine|agreed|agree|go|do|skip|drop|"
                       r"keep|correct|right|wrong|sure|nope|yep|yeah|give|explain|leave|not|both|good|approved|"
                       r"approve|later|defer)\b")
PLAIN = re.compile(r"(?i)\b(yes to (?:all|both|each|everything)|all (?:yes|good|fine|approved|of them|three|four|five)|"
                   r"agree(?:d)? (?:with|to) all|approve all|both of them|the (?:first|second|third|last) one|"
                   r"go with (?:the )?(?:first|second|third|recommend)|your recommendations?|as recommended|"
                   r"all your recommendations|yes,? (?:do|go ahead with) all)\b")


def items(block):
    out = []
    for m in ITEM.finditer(block):
        out.append((m.start(), m.group(1) or m.group(2)))
    return out


def run_lists(block):
    """The last run of a list in a block: items whose labels count up from 1 or A."""
    its = items(block)
    if not its:
        return None
    # take the last item labelled 1 or A, and the consecutive items after it
    starts = [i for i, (_, lab) in enumerate(its) if lab in ("1", "A")]
    if not starts:
        return None
    s = starts[-1]
    run = [its[s]]
    for pos, lab in its[s + 1:]:
        prev = run[-1][1]
        nxt = str(int(prev) + 1) if prev.isdigit() else chr(ord(prev) + 1)
        if lab == nxt:
            run.append((pos, lab))
    return run


rows = []
for path in sorted(glob.glob(FOLDER + "*.jsonl")):
    sid = os.path.basename(path)[:8]
    turns, meta = ex.parse_claude(path)
    claude_idx = [i for i, (r, _, _) in enumerate(turns) if r == "CLAUDE"]
    final_i = claude_idx[-1] if claude_idx else None
    prev_user = -1
    for i, (role, text, ts) in enumerate(turns):
        if not role.startswith("USER"):
            continue
        between = [j for j in range(prev_user + 1, i) if turns[j][0] == "CLAUDE"]
        prev_user = i
        num = bool(NUM_LINE.search(text) and len(NUM_LINE.findall(text)) >= 1) or bool(NUM_INLINE.search(text)) \
            or bool(NUM_PAIRS.search(text))
        plain = bool(PLAIN.search(text))
        if not (num or plain):
            continue
        # the last block before the human message that holds a list
        lst = None
        for j in reversed(between):
            r = run_lists(turns[j][1])
            if r and len(r) >= 2:
                lst = (j, r)
                break
        info = {"sid": sid, "ts": ex.stamp(ts), "human": ex.oneline(text)[:110], "hlen": len(text),
                "num": num, "plain": plain, "blocks_between": len(between)}
        if lst:
            j, r = lst
            block = turns[j][1]
            first, last = r[0][0], r[-1][0]
            # where the last item's text ends: the next blank line after it, or the block's end
            m = re.search(r"\n\s*\n", block[last:])
            last_end = last + m.start() if m else len(block)
            hidden = [lab for pos, lab in r if pos >= LIMIT]
            if j == final_i or len(block) <= LIMIT:
                verdict = "visible"
            elif first >= LIMIT:
                verdict = "WHOLLY beyond"
            elif hidden:
                verdict = "PARTLY beyond (items hidden)"
            elif last_end > LIMIT:
                verdict = "partly (last item's text cut)"
            else:
                verdict = "visible"
            info.update({"blen": len(block), "first": first, "last": last, "n": len(r),
                         "hidden": ",".join(hidden), "verdict": verdict})
        else:
            # any long block before it at all?
            lens = [len(turns[j][1]) for j in between]
            info.update({"verdict": "no list found", "blens": lens})
        rows.append(info)

json.dump(rows, open(os.path.dirname(os.path.abspath(__file__)) + "/answers.json", "w"), indent=1)
for r in rows:
    if "blen" in r:
        print(f"{r['sid']} {r['ts']} num={int(r['num'])} plain={int(r['plain'])} hlen={r['hlen']:5} "
              f"blen={r['blen']:5} items={r['n']} first={r['first']:5} last={r['last']:5} hidden=[{r['hidden']}] "
              f"{r['verdict']} | {r['human']}")
    else:
        print(f"{r['sid']} {r['ts']} num={int(r['num'])} plain={int(r['plain'])} hlen={r['hlen']:5} "
              f"blens={r['blens']} {r['verdict']} | {r['human']}")
