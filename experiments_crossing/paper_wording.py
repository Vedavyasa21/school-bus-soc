# Final wording of the running text.  Run by paper_audit_fixes.py after all numbers
# and references are in place.  paper_wording_1.txt and _2.txt hold the first words
# of a paragraph (after ###) and its new text.  Each paragraph must be found exactly
# once.  SHOW_WORD_DIFFS = True lists every number, citation or policy name that was
# moved or left out.  Most values left out of 5.3 and 5.4 are in Tables 15-23; the
# rest are in the result files.
TOK = re.compile(r"Safety-Aware|SA-Risk-Only|SA-Aging-Only|Drop-Expired|Zone-FIFO|P-Zone|Zone-LIFO|Global-LIFO|Bounded-Q4|Latest-Slot|P-EDF|EDF|FIFO"
                 r"|Fixed|SAFE|WARNING|CRITICAL|MinorCPU|TimingSimpleCPU|LONG_\w+|±?[−+]?\d+(?:[.,]\d+)*[%×]?|[≤≥<>→]")
word_diffs = []
for part_ in ("1", "2"):
    raw_ = open(f"{root}/experiments_crossing/paper_wording_{part_}.txt", encoding="utf-8").read()
    for block_ in raw_.split("### ")[1:]:
        head_, new_ = block_.rstrip("\n").split("\n")
        hit_ = [p for p in body_paras() if p.text.startswith(head_)]
        assert len(hit_) == 1 and len(hit_[0].runs) == 1, (head_, len(hit_), [len(p.runs) for p in hit_])
        a_, b_ = TOK.findall(hit_[0].text), TOK.findall(new_)
        if a_ != b_:
            word_diffs.append((head_, a_, b_))
        hit_[0].runs[0].text = new_
if globals().get("SHOW_WORD_DIFFS"):
    import difflib
    for h_, a_, b_ in word_diffs:
        print("##", h_, [(k, a_[i:j], b_[m:n]) for k, i, j, m, n in difflib.SequenceMatcher(None, a_, b_, False).get_opcodes() if k != "equal"])
