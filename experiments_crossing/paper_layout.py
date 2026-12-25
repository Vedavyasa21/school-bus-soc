# Moves whole blocks (text before a figure that does not fit) so that pages have
# fewer blank areas.  No text, number, table or picture is changed here.
W_ = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def at(start_):
    hit = [p._p for p in d.paragraphs if p.text.startswith(start_)]
    assert len(hit) == 1, (start_, len(hit))
    return hit[0]


def is_sect(e):
    return e.tag == W_ + "p" and e.find(W_ + "pPr/" + W_ + "sectPr") is not None


def span(a, b):                                       # a .. b, both included
    out = [a]
    while out[-1] is not b:
        out.append(out[-1].getnext())
    return out


def move(els, before):
    for e in els:
        before.addprevious(e)


def next_sect(e):
    while not is_sect(e):
        e = e.getnext()
    return e


def first_pic(cap):                                   # first picture paragraph above a caption
    e = cap
    while next(e.getprevious().iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"), None) is not None:
        e = e.getprevious()
    return e


# Table 1 at full width under Fig. 1, so that it is not split over two columns
cap1 = at("TABLE 1.")
tb1 = cap1.getnext()
gap1 = tb1.getnext()
end1 = next_sect(at("Fig. 1."))
move([cap1, tb1], end1)
gap1.getparent().remove(gap1)
full_w = [int(g.get(W_ + "w")) for g in at("TABLE 10.").getnext().find(W_ + "tblGrid")]
cols1 = tb1.find(W_ + "tblGrid").findall(W_ + "gridCol")
want_w = [round(sum(full_w) * f) for f in (.14, .43, .43)]
for g, w_ in zip(cols1, want_w):
    g.set(W_ + "w", str(w_))
for tr_ in tb1.findall(W_ + "tr"):
    for tc_, w_ in zip(tr_.findall(W_ + "tc"), want_w):
        tc_.find(W_ + "tcPr/" + W_ + "tcW").set(W_ + "w", str(w_))
tw_ = tb1.find(W_ + "tblPr/" + W_ + "tblW")
if tw_ is not None and tw_.get(W_ + "type") == "dxa":
    tw_.set(W_ + "w", str(sum(want_w)))

# Section 3: the text on Table 2 before Fig. 2
move([at("Table 2 lists")], first_pic(at("Fig. 2.")))

# Section 5.3 starts before Figs. 9 and 10; the figures then share a section with Table 14
s1 = next_sect(at("Figs. 9 and 10 show"))
fig_end = next_sect(at("Fig. 10."))
txt_end = next_sect(at("Queue backlog explains"))
move(span(at("5.3. Finite Long-Horizon"), txt_end.getprevious()), s1)
for e in (fig_end, txt_end):
    e.getparent().remove(e)

# Discussion in one piece, then the terminal figures
s2 = next_sect(at("Dual close-range gating"))
move(span(at("The policy ranking matters"), at("Under the assumed 3/6/9 ms")), s2)

# Section 5.1: the text before Fig. 6; Figs. 6 to 8 then share one section
s3 = next_sect(at("Table 9 and Fig. 6 summarize"))
fig6_end = next_sect(at("Fig. 6."))
txt6_end = next_sect(at("Because safety screening"))
move([at("On design seeds, dual"), at("Because safety screening")], s3)
for e in (fig6_end, txt6_end):
    e.getparent().remove(e)

# Fig. 2 and Fig. 7 a little smaller: Table 2 stays in one column, Fig. 7 fits under Fig. 6
for cap_, k_ in (("Fig. 2.", 0.8), ("Fig. 7.", 0.8)):
    for x in first_pic(at(cap_)).iter():
        if x.tag.endswith(("}extent", "}ext")) and x.get("cx"):
            x.set("cx", str(round(int(x.get("cx")) * k_)))
            x.set("cy", str(round(int(x.get("cy")) * k_)))

# Figs. 18 and 19 at 87 % (whole and in proportion), so that the references end on page 23
for cap_ in ("Fig. 18.", "Fig. 19."):
    e = first_pic(at(cap_))
    while not "".join(t.text or "" for t in e.iter(W_ + "t")).startswith(cap_):
        for x in e.iter():
            if x.tag.endswith(("}extent", "}ext")) and x.get("cx"):
                x.set("cx", str(round(int(x.get("cx")) * 0.87)))
                x.set("cy", str(round(int(x.get("cy")) * 0.87)))
        e = e.getnext()

# The separate section on AI tools is left out at the authors' request
h_ = at("AI ASSISTANCE DISCLOSURE")
t_ = h_.getnext()
assert "".join(x.text or "" for x in t_.iter(W_ + "t")).startswith("Generative AI tools were used")
for e in (h_, t_):
    e.getparent().remove(e)
fix(", with the AI assistance disclosed below.", ", with AI assistance.")
assert sum(p.text.startswith("Upon reasonable request, supporting simulation and experimental results and computer code can be obtained from the corresponding author.") for p in d.paragraphs) == 1
