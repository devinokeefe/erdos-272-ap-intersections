"""Audit the proof inventory and the reproduction instructions.

Run with python -I -B -S review.py.  Add --log PATH for a full driver log.
Only declared dependencies, internal consistency and file coverage are
checked here.  The numerical verification is in verify.py.
"""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import ast
import graphlib
import hashlib
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PAPER = ROOT / "article"
CHECK = ROOT / "check"
STAGES = "initial common bridge infinite star pairs teen twenties three five six four large".split()


def require(value, message):
    if not value:
        raise ValueError(message)


def once(items, topic):
    counts = Counter(items)
    clashes = [k for k in counts if counts[k] != 1]
    require(not clashes, f"Duplicate {topic} {clashes}")
    return set(counts)


def compare(a, b, topic):
    require(a == b, f"{topic}, unexpected {sorted(a-b)}, missing {sorted(b-a)}")


def read(path):
    return path.read_text(encoding="utf-8")


def expected_data():
    """Independent file schedule. Domain coverage inside each file is a stage check."""
    def names(s, lo, hi):
        return {f"{s}{n}.xz" for n in range(lo, hi+1)}

    data = {stage: set() for stage in STAGES}
    for key in "BDGM":
        data["teen"].update(names(key, 13, 19))
    for key in ("Q", "W", "DUO"):
        data["teen"].update(names(key, 15, 19))
    data["teen"].update(names("L", 13, 14))
    for prefix, lo, hi in (("price",20,22), ("double",20,23), ("supports",21,27)):
        data["twenties"].update(f"data/{prefix}{n}-0.xz" for n in range(lo, hi+1))
    data["five"] = names("rows", 20, 38) | {"rows49.xz"} | names("prices", 28, 33)
    data["large"] = {s + ".xz" for s in "lower inner nearby middle center west east".split()}
    return data


def check_data():
    files = {p.relative_to(CHECK).as_posix() for p in CHECK.rglob("*.xz")}
    expected = {f"{s}/{r}" for s, v in expected_data().items() for r in v}
    compare(files, expected, "Certificate files")
    records = [row.split("\t") for row in read(ROOT / "DATA.tsv").splitlines()[1:]]
    compare(once([row[0] for row in records], "inventory file"),
            {"check/"+r for r in files}, "Compressed inventory")
    for name, size, uncompressed, number, cost in records:
        require(int(size) == (ROOT/name).stat().st_size and
                min(int(uncompressed), int(number), int(cost)) > 0, f"Check inventory {name}")
    print("Certificate streams", len(files), "bytes", sum((CHECK/f).stat().st_size for f in files))


# Each line groups material proved together. The order is topological,
# independent of the order of exposition. Listed inputs add implicit
# dependencies, also where no cross-reference is printed.
# Name | principal label | short description | extra inputs | check stages
PLAN = """
Basics | lem:common | Construction, windows, privacy and common point | | initial
Grids | lem:grid | Rows through a progression | Basics | common
Prices | lem:blocks | First contacts and two lists | Grids | common
Roots | lem:rates | Rooted costs and enclosure | Basics | common
Tariff | four:tariff | Intrinsic triples | Basics | four
Labels | labels:bound | Deletion of one site | Basics | four large
Charts | eq:dual | Integer combinations and row generation | Basics |
Color | four:colors | Coloring at a pivot, including minimum three | Basics | four
Start | initial:bound | All orders through twelve | Basics | initial
FifthTools | five:six | General prices, occupancy and catalogues | Charts Prices Tariff | five
LargeTools | large:near | Occupied triples, pivots and several deletions | Roots Labels FifthTools | large
Height | lem:bridge | A large shortest omitter and the infinite range | LargeTools | bridge infinite
Star | lem:star | A large shortest omitter with short members allowed | Height | star
Sixth | six:bound | Prefixes and minimum at least six | Height FifthTools | six
Fifth | five:bound | Minimum at least five through 36, minimum five to 79 | Sixth | five
Fourth | four:bound | Minimum four and lower-order auxiliary tests | Fifth Sixth Color | four
Large | large:bound | Minimum at least four at 80 to 999 | LargeTools Height | large
Multiple | pairs:multiple | Several actual pairs and witnesses at 13 to 27 | Charts Start | pairs
Center | three:center | One-site counts, unconditional conclusion from 52 | Star Prices | three
Exclusive | three:shortpair | One exclusive triple with a unique pair at 13 to 27 | Multiple Center Color | three
Pairs | pairs:bound | Two-site transversal, all orders | Multiple Center Exclusive Start | pairs
AfterPairs | three:shortlinks | Links without a pair at 20 to 27 and center at 28 to 51 | Pairs Center | three
Triples | three:bound | A triple from 28 and the common-pair estimates | Pairs AfterPairs Fifth | three
Repeat | repeat:bound | Two repeated triples and the short-order criterion | Charts | teen twenties
Teen | teen:bound | Minimum at least three at 13 to 19 | Pairs Repeat | teen
Middle | twenties:bound | Minimum at least three at 20 to 27 | Pairs Teen Repeat AfterPairs Triples | twenties
Conclusion | thm:main | Maximum at every positive order | Basics Start Teen Middle Pairs Triples Fourth Fifth Sixth Large Height |
Stability | thm:stability | Further results on families with no common point | Conclusion |
"""


def plan():
    book = {}
    for row in PLAN.strip().splitlines():
        name, label, title, deps, stages = (s.strip() for s in row.split("|"))
        require(name not in book and set(stages.split()) <= set(STAGES), row)
        book[name] = (label, title, set(deps.split()), stages.split())
    compare({s for *_, stages in book.values() for s in stages}, set(STAGES), "Stage index")
    return book


def articles():
    """Follow all TeX inputs, requiring one visit to each file."""
    files = {}

    def visit(file):
        require(file not in files and re.fullmatch(r"[a-z0-9/]+", file), file)
        src = read(PAPER / (file + ".tex"))
        src = re.sub(r"(?<!\\)%[^\n]*", "", src)
        files[file] = src
        for f in re.findall(r"\\input\{([^}]+)\}", src):
            visit(f)

    visit("main")
    visit("overview")
    compare({f+".tex" for f in files}, {p.relative_to(PAPER).as_posix() for p in PAPER.rglob("*.tex")},
            "TeX input files")
    tex = "\n".join(files.values())
    labels = once(re.findall(r"\\label\{([^}]+)\}", tex), "label")
    refs = re.findall(r"\\(?:eq|page)?ref\{([^}]+)\}", tex)
    require(set(refs) <= labels, f"Unresolved labels {set(refs)-labels}")
    keys = once(re.findall(r"\\bibitem\{([^}]+)\}", tex), "bibliography item")
    cites = {k.strip() for c in re.findall(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}", tex)
             for k in c.split(",")}
    compare(cites, keys, "Bibliography")
    print("Manuscript", len(files), "files,", len(labels), "labels,", len(refs), "references,",
          len(keys), "bibliography items")
    return files, labels


# Split the proofs at mathematical boundaries. In particular, a call
# to the coloring lemma is not a call to the minimum-four conclusion.
WHOLE = {
    "Basics": "basic",
    "Grids": "grids",
    "Color": "color",
    "Fourth": "four",
    "Prices": "prices",
    "Roots": "roots",
    "Tariff": "tariff",
    "Labels": "labels labelsplus",
    "Charts": "charts",
    "Start": "initial",
    "FifthTools": "five/occupancy five/moments five/tariff five/palette five/native five/chart",
    "Height": "bridge infinite",
    "Star": "star",
    "Sixth": "six",
    "Fifth": "five five/quintuples five/marks five/seven five/retained five/distinguished five/local five/final",
    "Triples": "three three/empty three/prefix three/thresholds three/positions",
    "Repeat": "repeat twenties/prices",
    "Teen": "teen",
    "Middle": "twenties twenties/supports twenties/quartets twenties/pair twenties/classes twenties/centre twenties/links",
    "Conclusion": "join intro",
    "Stability": "stability",
    "Guide": "main audit sources overview",
}
PARTS = {
    "large": ("Large", ("large:triple", "LargeTools"), ("large:centers", "Large")),
    "pairs": ("Pairs", ("pairs:multiple", "Multiple"), ("pairs:geometry", "Pairs")),
    "three/links": ("Center", ("three:shortpair", "Exclusive")),
}


def segments(files):
    require(not (set(PARTS) & {s for v in WHOLE.values() for s in v.split()}), "Overlapping files")
    used = []
    for block, names in WHOLE.items():
        for file in names.split():
            used.append(file)
            yield block, files[file]
    for file, (block, *cuts) in PARTS.items():
        used.append(file)
        rest = files[file]
        for label, following in cuts:
            cut = rest.index(r"\label{" + label + "}")
            yield block, rest[:cut]
            block, rest = following, rest[cut:]
        yield block, rest
    compare(once(used, "section assignment"), set(files), "Section assignment")


def dependencies(files, labels):
    """Test the declared proof order against inter-block references.

    Within-block proofs, implicit uses and the interpretation of references
    still need a mathematical reader. Three mixed sections deserve care.
    """
    book = plan()
    parts = list(segments(files))
    lab = {s: b for b, src in parts for s in re.findall(r"\\label\{([^}]+)\}", src)}
    compare(set(lab), labels, "Labels in blocks")
    lab.update({
        "sec:intro": "Basics", "lem:replace": "Basics",  # conditional statement
        "three:discount": "Prices",                      # elementary restatement
        "three:shortlinks": "AfterPairs",                 # u = 0 only
    })
    graph = {b: set(row[2]) for b, row in book.items()}
    for b, (label, _, _, _) in book.items():
        require(lab.get(label) == b, f"Wrong section for {b}, label {label}")
    allowed = Counter()
    for b, src in parts:
        if b == "Guide":
            continue
        for r in re.findall(r"\\(?:eq|page)?ref\{([^}]+)\}", src):
            to = lab[r]
            if b == "Conclusion" and r == "thm:stability":
                # The introduction announces a consequence, never used
                # to prove the main result. No such exemption in the proof.
                pointer = r"Theorem~\ref{thm:stability}"
                require(src == files["intro"] and src.count(r"\ref{thm:stability}") == 1
                        and "In fact, "+pointer+" shows that the maximum without a common point"
                        in " ".join(src.split()), "Check forward pointer to additional results")
                continue
            if (b, r) in (("Center", "pairs:bound"), ("Exclusive", "pairs:bound")):
                # In Center these are three independence statements and one
                # use on 28..51. In the shared proof of the two short lemmas
                # the case without a pair alone uses Pairs.
                allowed[b] += 1
                graph["AfterPairs"].add("Pairs")
            elif to != b and to != "Guide":
                graph[b].add(to)
    require(allowed == {"Center": 4, "Exclusive": 1}, f"Recheck conditional pair references {allowed}")
    link_text = " ".join(files["three/links"].split())
    conditions = (
        r"For \(n\ge52\) this holds independently of Proposition~",
        "particular, do not use Proposition~",
        r"For \(28\le n\le51\), apply Proposition~",
        "Thus no application of Proposition~",
        "without a pair we can then use Proposition~",
    )
    for prefix in conditions:
        require(link_text.count(prefix + r"\ref{pairs:bound}") == 1,
                f"Review the scope of {prefix} in the link argument")
    for b, deps in graph.items():
        require(deps <= book.keys(), f"Missing dependencies for {b}")
    # Check for actual cycles and for forward edges in the supplied reading order.
    tuple(graphlib.TopologicalSorter(graph).static_order())
    previous = set()
    for b in book:
        require(graph[b] <= previous, f"Misordered dependencies of {b} {graph[b]-previous}")
        previous.add(b)

    def ancestors(b):
        inputs = set()
        for v in graph[b]:
            inputs.add(v)
            inputs.update(ancestors(v))
        return inputs

    for b in ("Center", "Exclusive", "Multiple", "Color", "Height", "Sixth"):
        require("Pairs" not in ancestors(b), f"Upstream dependency on pair result at {b}")
    compare(ancestors("Conclusion"), set(book) - {"Conclusion", "Stability"}, "Blocks used")
    print("Declared proof order", len(book), "blocks,", sum(map(len,graph.values())),
          "direct inputs, no cycles")
    return book, graph


# Printed ranges and reserves. The tests use the statement region, so a
# matching formula in the proof does not compensate for a changed statement.
STATEMENTS = {
    "initial:bound": ("initial", r"1\le n\le12", r"\card\F\le B(n)"),
    "pairs:bound": ("pairs", "Case U", r"\card\F\le B(n)"),
    "teen:bound": ("teen", r"13\le n\le19", r"at most \(B\)"),
    "twenties:bound": ("twenties", r"20\le n\le27", "minimum size at least three", r"at most \(B(n)\)"),
    "three:bound": ("three", r"n\ge28", "member of size three", r"\card{\F}\le B(n)"),
    "four:bound": ("four", r"28\le n\le79", "m=4", r"\card\F\le B(n)"),
    "five:bound": ("five", r"20\le n\le36", r"m\ge5", r"37\le n\le79", "m=5", "B(n)-1"),
    "six:bound": ("six", r"37\le n\le79", "minimum size at least six", r"at most \(B(n)\)"),
    "large:bound": ("large", r"80\le n\le999", "minimum size at least four", r"at most \(B(n)\)"),
    "prop:infinite": ("infinite", r"n\ge1000", "minimum size at least four", "B(n)-N"),
}


def tight(s):
    return "".join(s.split())


def literal(path, name):
    for node in ast.parse(read(path)).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == name:
            return ast.literal_eval(node.value)
    raise ValueError(f"Cannot find {name} in {path}")


def coverage(files):
    for label, (file, *phrases) in STATEMENTS.items():
        token = r"\begin{proposition}\label{" + label + "}"
        rest = files[file].split(token)[1].split(r"\end{proposition}")[0]
        for phrase in phrases:
            require(tight(phrase) in tight(rest), f"Recheck {label} against {phrase}")
    formula = r"B(n)=1+\binomn2+\left\lfloor\frac{n-1}{4}\right\rfloor"
    for file in ("intro","overview"):
        require(formula in tight(files[file]), f"Statement of the proposed maximum in {file}")
    intro = tight(files["intro"])
    for clause in (r"\{0,\ldots,n-1\}", r"\{x+id:0\lei<k\}", r"k,d\ge1", r"R\neT",
                   r"Foreveryinteger\(n\ge1\)",r"t(n)=B(n)"):
        require(clause in intro, "Statement and hypotheses " + clause)
    conclusion = tight(files["stability"]).split(r"\label{thm:stability}")[1].split(r"\end{theorem}")[0]
    for clause in (r"n\ge14\,400", r"B-\Delta", r"\Delta\leN^2/4000",
                   r"m_0\le\frac{100}7(\Delta+5N)", r"\binom{N-\cardW}2\lem_0",
                   r"D=1+\binomn2"):
        require(clause in conclusion, "Stability statement " + clause)
    for file in ("main", "intro", "overview"):
        require(r"n\ge14\,400" in tight(files[file]), f"Stability threshold in {file}")
    reduction = tight(files["join"])
    for clause in (r"\label{lem:replace}", r"\item[U]Somepairmeetseveryrow.",
                   r"\item[T]Nopairmeetseveryrowand\(m=3\).",
                   r"\item[L]Nopairmeetseveryrowand\(m\ge4\)."):
        require(clause in reduction, "Case split and replacement " + clause)
    require(list(files)[:4] == ["main","intro","basic","join"] and
            "casetableinSection3" in tight(files["overview"]), "Overview section number")
    for phrase in (r"224|\F|", r"18\,578", r"224\cdot83", "419"):
        require(phrase in tight(files["overview"]), "Overview arithmetic")
    require(r"18\,578<18\,592=32\cdot7\cdot83" in tight(files["audit"]),
            "Comparison in the worked example")
    require(r"\(617\)" in files["pairs"] and r"14\,028\,186" in files["pairs"],
            "Witness count")
    require("92 compressed files" in " ".join(read(ROOT/"README.md").split()) and
            sum(len(v) for v in expected_data().values()) == 92, "Number of data files")
    deduction, gap, rest = reduction.partition(r"\end{proof}")
    require(gap and deduction.count(r"Table~\ref{tab:cases}") == 1, "Case table reference")
    first, end, _ = rest.partition(r"\end{table}")
    require(end and first.startswith(r"\begin{table}") and
            first.count(r"\label{tab:cases}") == 1, "Case table location")
    for clause in (r"\ref{initial:bound}excludes\(n\le12\)",
                   r"\ref{pairs:bound}nopaircanmeetalltherows",
                   r"13\le n\le19\)applyProposition~\ref{teen:bound}",
                   r"20\le n\le27\)applyProposition~\ref{twenties:bound}",
                   r"n\ge28\)arowofsizethreeisexcludedbyProposition~\ref{three:bound}"):
        require(tight(clause) in deduction, f"Review deduction near {clause}")
    start_table = r"\toprule n&m=4&m=5&m\ge6\\\midrule"
    _, head, body = first.partition(tight(start_table))
    table, foot, _ = body.partition(r"\\\bottomrule\end{array}")
    require(head and foot and first.count(r"\midrule") == 1, "Case table headings")
    start = 28
    rows = []
    for row in table.split(r"\\"):
        interval, *cells = row.split("&")
        require(len(cells) == 3 and start is not None, "Misplaced table row")
        if interval.startswith(r"n\ge"):
            lo, hi = int(interval[4:]), None
        else:
            lo, hi = map(int, interval.split(r"\text{--}"))
        require(lo == start and (hi is None or hi >= lo), f"Gap or overlap {interval}")
        names = [re.fullmatch(r"\\ref\{([a-z:]+)\}", cell)[1] for cell in cells]
        # Check each integer, not just the first one. The terminal case is
        # an open-ended proposition, and may start no earlier than 1000.
        if hi is None:
            require(lo == 1000 and names == ["prop:infinite"]*3, "Infinite tail")
        else:
            require(hi < 1000, "Finite table extent")
            for n in range(lo, hi+1):
                correct = (["four:bound", "five:bound", "five:bound" if n <= 36 else "six:bound"]
                           if n <= 79 else ["large:bound"]*3)
                require(names == correct, f"Wrong proof assignment at {n}")
        rows.append((lo, hi, names))
        start = None if hi is None else hi+1
    require(start is None, "Missing infinite tail")
    parts = literal(CHECK/"large"/"check.py", "PARTS")
    lo = 80
    for first, last, stem in parts:
        require(lo == first <= last <= 999, f"Check division near {first}")
        lo = last+1
    compare(once([s+".xz" for _,_,s in parts], "large range"), expected_data()["large"],
            "Large partitions")
    require(lo == 1000, "Incomplete large partitions")
    print("Checked the printed case table, the final bound statements and the seven large intervals")
    return rows


FILE = re.compile(r"(?<![A-Za-z0-9._/-])([A-Za-z0-9][A-Za-z0-9._/-]*\.(?:py|rs|txt|md|tsv|xz|tex))\b")
COMMAND = re.compile(r"python(?:3)? (?:-I )?-B -S ([a-z0-9_/]+\.py)([ a-zA-Z0-9_.-]*)")
LOCAL = {"roots":"common", "grids":"common", "prices":"common",
         "labels":"four", "tariff":"four", "charts":"common", "color":"four",
         "basic":"initial"}


def resolve(name, local):
    if name == "INDEX.md":
        return PAPER/name
    if name in ("README.md", "verify.py", "review.py", "inventory.py", "DATA.tsv", "PROOF.md"):
        return ROOT/name
    if name.startswith(("article/", "check/")):
        return ROOT/name
    if local == "article" and name.endswith(".tex"):
        return PAPER/name
    if "/" in name:
        return CHECK/name
    return CHECK/local/name


def verification_index(files):
    """Match the printed numbering, implementation links and compressed inputs.

    This is a documentary cross-check. It cannot establish that an
    implementation proves the inequality attributed to it.
    """
    def visit(part):
        for line in files[part].splitlines():
            child = re.fullmatch(r"\\input\{([^{}]+)\}", line.strip())
            if child:
                yield from visit(child[1])
            else:
                yield line.strip()

    # Use input order, including a subsection inserted from another file.
    sections, results, locations = {}, {}, defaultdict(set)
    counters = [0, 0, 0]
    seq = 0
    names = ("section", "subsection", "subsubsection")
    for line in visit("main"):
        tag = re.match(r"\\(section|subsection|subsubsection)\{(.+)\}", line.split(r"\label{")[0])
        if tag:
            level = names.index(tag[1])
            counters[level] += 1
            counters[level+1:] = [0]*(2-level)
            if level == 0:
                seq = 0
            number = ".".join(map(str, counters[:level+1]))
            sections[number] = tag[2].replace("--", "–")
        theorem = re.match(r"\\begin\{(theorem|lemma|proposition|corollary|example|remark|definition)\}", line)
        if theorem:
            seq += 1
            label = re.search(r"\\label\{([^}]+)\}", line)
            require(label, "Numbered result without a label")
            results[f"{counters[0]}.{seq}"] = (theorem[1].capitalize(), label[1])
            locations[label[1]].add(number)
        # Some propositions are proved in a later subsection.
        if line.startswith(r"\begin{proof}["):
            for key in re.findall(r"\\ref\{([^{}]+)\}", line):
                locations[key].add(number)
    require(len(results) == 79 and counters[0] == 23, "Numbering has changed")
    require(not any(FILE.search(s.replace(r"\_", "_")) or ".zip" in s
                    for f,s in files.items() if f != "sources"),
            "Put implementation filenames in the verification index")
    index = read(PAPER/"INDEX.md")
    guide, sep, inputs = index.partition("## Compressed inputs\n")
    require(sep and "[verification index](article/INDEX.md)" in read(ROOT/"README.md"),
            "Missing verification index or input tables")
    places, associations, functions = [], [], []
    cross = {}
    for row in guide.splitlines():
        if not row.startswith("| §"):
            continue
        _, where, what, sources, _ = [s.strip() for s in row.split("|")]
        pos = where[1:]
        parts = what.split(" · ")
        require(sections.get(pos) == parts[0], f"Index heading {pos}")
        places.append(tuple(map(int, pos.split("."))))
        labels = []
        if len(parts) > 1:
            kind, numbers = parts[1].split(" ", 1)
            for num in numbers.split(" and "):
                require(num in results and results[num][0] == kind.rstrip("s")
                        and num.split(".")[0] == pos.split(".")[0],
                        f"Numbered result for {pos}")
                key = results[num][1]
                require(pos in locations[key], f"Index gives {key} in the wrong subsection")
                labels.append(key)
        links = re.findall(r"\[\x60([^\x60]+)\x60\]\(\.\./([^)]+)\)(?: \(([^)]+)\))?", sources)
        require(links and len(links) == sources.count("]("), f"Links at {pos}")
        for short, path, extra in links:
            require(path == "check/"+short and (ROOT/path).is_file(), f"Index file {path}")
            associations.append((pos,path))
            routines = re.findall(r"\x60([a-zA-Z_0-9]+)\x60", extra)
            for fn in routines:
                require(re.search(r"\b(?:def|fn)\s+" + re.escape(fn) + r"\s*\(", read(ROOT/path)),
                        f"Missing {fn} in {path}")
                functions.append((pos,path,fn))
            for label in labels:
                cross.setdefault(label,set()).update((short,fn) for fn in routines)
    require(sorted(places) == places and len(set(places)) == 84,
            "Order or coverage of index sections")
    require(len(once(associations,"section and file")) == 134, "Source index coverage")
    for label, check in (("labels:bound",("four/labels.py","upper")),
                         ("five:native",("five/native.py","pitch")),
                         ("six:area",("six/area.py","top"))):
        require(check in cross.get(label,set()), f"Missing link for {label}")
    require(("12.3","check/teen/L13.xz") in associations and
            ("12.3","check/teen/example.py","example") in functions,
            "Worked example and certificate")
    require("Worked chart at 13 sites 250 914 18578 18592" in guide, "Example output in index")
    for row in inputs.splitlines():
        if re.match(r"\| \d", row):
            nums = re.split(r", |–", row.split("|")[1].strip())
            require(all(s in sections for s in nums), f"Unknown section in input table {nums}")
    # Count each data file once, regardless of the number of arguments using it.
    links = re.findall(r"\[([^\]]+)\]\(\.\./(check/[^)]+\.xz)\)", inputs)
    wanted = {"check/"+s+"/"+f for s,group in expected_data().items() for f in group}
    compare(once([name for _,name in links], "input link"), wanted, "Compressed inputs in index")
    ranges = dict(zip("lower inner nearby middle center west east".split(),
                      "80–102 103–151 152–200 201–249 250–349 350–479 480–999".split()))
    for value, name in links:
        stem = Path(name).stem
        key = ranges[stem] if stem in ranges else re.fullmatch(r"[a-zA-Z]+(\d+)(?:-0)?",stem)[1]
        require(value == key, f"Wrong order for {name}")
    print("Verification index", len(set(places)), "locations,", len(associations), "source links,",
          len(functions), "routine names and", len(links), "compressed inputs")


def documentation(files, labels):
    """Check literal paths, local links and the advertised driver interface."""
    verify = ROOT/"verify.py"
    commands = set()
    count = 0
    sources = []
    for file, s in files.items():
        part = file.split("/")[0]
        sources.append((file, s.replace(r"\_", "_"), LOCAL.get(part, part)))
    verification_index(files)
    guides = [ROOT/"README.md", ROOT/"PROOF.md", PAPER/"INDEX.md", *(CHECK/b/"README.md" for b in STAGES)]

    if (PAPER/"README.md").is_file():
        guides.append(PAPER/"README.md")
    for path in guides:
        doc = read(path)
        # Count each linked index path once, omitting its displayed alias.
        names = doc
        if path.name == "INDEX.md":
            names = re.sub(r"\[\x60[^\x60]+\x60\]\(", "](", doc).replace("](../", "](")
        sources.append((path.name, names, path.parent.name))
        for link in re.findall(r"\]\(([^)]+)\)", doc):
            if link.startswith(("http://", "https://")):
                continue
            target = link.split("#", 1)[0]
            require((path.parent/target).exists(), f"Missing link {link} in {path}")
        for label in re.findall(r"\x60([a-z0-9]+:[a-z0-9-]+)\x60", doc):
            require(label in labels, f"Stale label {label} in {path}")
    for file, s, local in sources:
        for name in FILE.findall(s):
            p = resolve(name, local)
            require(p.is_file() and p.resolve().is_relative_to(ROOT), f"{file}, check path {name}")
            count += 1
        for exe, tail in COMMAND.findall(s):
            require((ROOT/exe).is_file(), f"{file}, command target {exe}")
            args = tail.strip().rstrip(".").split()
            commands.add((exe, *args))
            if exe == "verify.py":
                if "--jobs" in args:
                    i = args.index("--jobs")
                    require(1 <= int(args[i+1]) <= len(STAGES), f"Bad job count {args}")
                    del args[i:i+2]
                if args and args[0] == "--only":
                    require(len(args) > 1 and set(args[1:]) <= set(STAGES), f"Bad selection {args}")
                else:
                    require(args in ([], ["--list"], ["--integrity-only"]), f"Bad arguments {args}")
            elif exe in ("review.py", "inventory.py", "article/build.py"):
                supported = {"review.py":[[],["--log", "replay.log"]],
                             "inventory.py":[[]], "article/build.py":[["--repeat"]]}
                require(args in supported[exe], f"Review options {exe} {args}")
                if args:
                    require('"' + args[0] + '"' in read(ROOT/exe), f"Check {args[0]} in {exe}")
            elif exe.startswith("check/") and args and args[0].startswith("--"):
                require('"' + args[0] + '"' in read(ROOT/exe) or "'" + args[0] + "'" in read(ROOT/exe),
                        f"Unknown local option {args[0]}")
    for name in STAGES:
        require((f"check/{name}/check.py",) in commands, f"Missing direct command for {name}")
    require(("verify.py",) in commands, "No full verification command")
    compare(set(literal(verify, "TERMINAL")), set(STAGES), "Completion messages")
    for cmd in (("article/build.py", "--repeat"), ("inventory.py",), ("review.py",),
                ("review.py", "--log", "replay.log"), ("verify.py", "--jobs", "5")):
        require(cmd in commands, f"Missing command {cmd}")
    names = literal(verify, "STAGES")
    require(list(names) == STAGES, "Driver stage order")
    compare({p.name for p in CHECK.iterdir() if p.is_dir() and p.name != "__pycache__"},
            set(STAGES), "Stage folders")
    listed = subprocess.check_output([sys.executable, "-I", "-B", "-S", verify, "--list"], text=True)
    require([z.split()[0] for z in listed.splitlines()] == STAGES, "Driver --list")
    md = re.findall(r"\|\s*\[([a-z]+)\]\(check/([a-z]+)/README.md\)", read(ROOT/"README.md"))
    require(md == [(s,s) for s in STAGES], "README calculation table")
    # The computational index is in the supplement. Check its section
    # numbers against the manuscript in TeX input order.
    usage = {
        "initial": "basic initial", "common": "grids prices roots pairs",
        "bridge": "bridge", "infinite": "infinite", "star": "star", "pairs": "pairs",
        "teen": "charts teen repeat", "twenties": "repeat twenties", "three": "three",
        "five": "five", "six": "six", "four": "tariff four", "large": "labels large",
    }
    chapters = [f for f, text in files.items() if r"\section{" in text]
    require(chapters[:3] == ["intro", "basic", "join"] and chapters[11] == "charts",
            "Section numbers in the overview")
    require(all(files[f].count(r"\section{") == 1 for f in chapters), "One section per file")
    doc = read(ROOT/"README.md")
    for stage in STAGES:
        numbers = ", ".join(str(chapters.index(f)+1) for f in usage[stage].split())
        require(doc.count(f"| [{stage}](check/{stage}/README.md) | {numbers} |") == 1,
                f"Section list for {stage}")
    require(r"\input{audit}" in files["charts"] and r"\ref{sec:charts}" in files["join"]
            and "InSection12.3" in tight(files["overview"]), "Worked certificate location")
    require("python -I -B -S verify.py" in doc and
            f"All {len(STAGES)} verification stages passed." in doc, "Replay instructions")
    for file in CHECK.rglob("*.py"):
        ast.parse(read(file), filename=str(file))
    for file in CHECK.rglob("*.rs"):
        for src in re.findall(r'include!\("([^"]+)"\)', read(file)):
            require((file.parent/src).is_file(), f"Missing Rust source {file} {src}")
    print("Checked", count, "file references,", len(commands), "documented commands and",
          len(STAGES), "stage interfaces")


def transcript(path):
    raw = path.read_bytes()
    log = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    lines = log.splitlines()
    require(lines and lines[-1] == f"All {len(STAGES)} verification stages passed.", "Not a full success log")
    started, passed, streams = set(), set(), defaultdict(Counter)
    last = {}
    terminal = literal(ROOT/"verify.py","TERMINAL")
    expected = expected_data()
    durations = {}
    for line in lines:
        require(not line.startswith("FAILED "), "Failed stage in log")
        if line.startswith("START "):
            stage = line[6:]
            require(stage in STAGES and stage not in started, f"Unexpected {line}")
            started.add(stage)
        elif line.startswith("PASS "):
            tag, stage, seconds, unit, num, a, b = line.split()
            require(stage in started and stage not in passed, f"Out-of-order result {line}")
            require((unit, a, b) == ("seconds","certificate","files"), line)
            require(int(num) == len(expected[stage]), f"Certificate count {stage}")
            targets = Counter(Path(f).name for f in expected[stage])
            if stage == "teen":
                targets["L13.xz"] += 1
            require(streams[stage] == targets, f"Inconsistent stream receipts {stage}")
            require(last.get(stage) == terminal[stage], f"Incomplete output {stage}")
            durations[stage] = seconds
            passed.add(stage)
        elif line.startswith("["):
            stage, _, payload = line[1:].partition("]")
            payload = payload.lstrip()
            require(stage in started and stage not in passed, f"Stage output out of order {stage}")
            last[stage] = payload
            if payload.startswith("Certificate "):
                streams[stage][payload.split(" ", 1)[1]] += 1
    compare(passed, set(STAGES), "Reported stages")
    require(lines.count("Consistency checks passed.") == 1, "Missing consistency checks")
    require(lines.count("Compressed file inventory verified.") == 1, "Missing inventory check")
    identity = hashlib.sha256((ROOT/"SHA256SUMS").read_bytes()).hexdigest()
    require(lines.count("Input inventory SHA256 " + identity) == 1, "Different input inventory")
    counts = [s for s in lines if re.fullmatch(r"Matched \d+ files to SHA256SUMS", s)]
    require(len(counts) == 2 and counts[0] == counts[1], "Missing input check")
    require(lines[0] == lines[-3] == counts[0] and lines[-2].startswith("Elapsed "),
            "Inventory checks must bracket the stage outputs")
    require(lines[1] == "Input inventory SHA256 " + identity, "Opening manifest digest")
    require(int(counts[0].split()[1]) == len(read(ROOT/"SHA256SUMS").splitlines()),
            "File count in the run log")
    plan_lines = [s.split(" with at most ")[0] for s in lines if s.startswith("Plan ")]
    require(len(plan_lines) == 1 and sorted(plan_lines[0].split()[1:]) == sorted(STAGES),
            "Unexpected verification plan")
    for message in ("[pairs] Passed explicit AP enumeration [458955, 617, 14028186, 29986]",
                    "[teen] Worked chart at 13 sites 250 914 18578 18592"):
        require(lines.count(message) == 1, "Missing independent check " + message)
    print("Transcript complete. Reported stage durations in seconds")
    for stage in STAGES:
        print(stage, durations[stage])


def thresholds(files):
    """Compare the printed omitter tables, their implementation and callers.

    Exactly the branch structures printed here are supported. Any change
    in those structures calls for a fresh review of the transfers.
    """
    from math import isqrt
    bridge = tight(files["bridge"].split(r"\end{lemma}")[0])
    data = {}
    for a, b, c, d in re.findall(r"(\d+)\\text\{--\}(\d+)&(\d+)&(\d+)",bridge):
        for n in range(int(a), int(b)+1):
            require(n not in data, "Repeated bridge order")
            data[n] = int(c), int(d)
    compare(set(data), set(range(15,676)), "Bridge intervals")
    require(r"n\ge676&27\sqrtn/20&27\sqrtn/20" in bridge, "Bridge tail")
    for n in range(676,1001):
        data[n] = (isqrt((729*n-1)//400)+1,)*2

    short = tight(read(CHECK/"bridge"/"fine.rs").split("fn short(")[1])
    require("fornin15..=151{" in short, "Short bridge range")
    for j, variable in enumerate(("basic","strong")):
        table = short.split(f"let{variable}=matchn" + "{")[1].split("};")[0]
        lo = 15
        for row in table.strip(",").split(","):
            key, entry = row.split("=>")
            first, last = (lo,151) if key=="_" else map(int,key.split("..="))
            require(lo == first <= last <= 151, "Short bridge join")
            for n in range(lo,last+1):
                v = data[n][0] if entry=="basic" else int(entry)
                require(v == data[n][j], f"{variable} bridge entry {n}")
            lo = last+1
        require(lo == 152, "End of short bridge")
    for part in ("solve(data,n,strong,n-1)", "solve(data,n,basic,0)",
                 "(24..=27).contains(&n)", "ell=ifn==24{8}else{9}", "solve(data,n,ell,4)"):
        require(part in short, "Short bridge " + part)
    for part in (r"\card\F\leB(n)-4",r"n=24,\s_0\ge8", r"25\len\le27,\s_0\ge9"):
        require(part in bridge, "Reserve for triple at 24 to 27")
    middle = tight(read(CHECK/"bridge"/"middle.rs").split("fn middle(")[1])
    require("start=152;" in middle and "assert_eq!(start,676)" in middle, "Middle bridge limits")
    lo = 152
    for hi, t, step in re.findall(r"\((\d+),(\d+),(\d+)\)", middle):
        require(lo <= int(hi) and int(step) > 0, "Middle bridge order")
        for n in range(lo,int(hi)+1):
            require(data[n] == (int(t),)*2, f"Middle bridge transfer {n}")
        lo = int(hi)+1
    require(lo == 676, "End of middle bridge")

    def interval(a,b):
        return str(a)+r"\text{--}"+str(b)

    def staircase(path, function, start, stop, test, final, last):
        source = read(CHECK/path).split("def "+function+"(n):")[1].split("\ndef ")[0]
        bounds = {}
        lo = start
        for edge, v in re.findall(r"if n "+test+r" (\d+):\s+return (\d+)", source):
            hi = int(edge) - (test == "<")
            require(lo <= hi < stop, path)
            bounds[lo,hi] = int(v)
            lo = hi+1
        require(tight(source).endswith("return"+final), "End of " + path)
        bounds[lo,stop] = last
        return bounds

    triples = staircase("three/ranges.py","threshold",28,999,"<=","(n+11)//12",r"\ceil{n/12}")
    section = tight(files["three/thresholds"])
    group = tight(read(CHECK/"three"/"ranges.py").split("def verify_group(")[1].split("def check(")[0])
    require(r"every\(4\ler\les\les_{\max}\)" in section and
            "cap=max(threshold(i)-1foriinrange(first,n+1))" in group and
            "forrinrange(4,cap+1):" in group and
            "forsinrange(r,cap+1):forseveralin(False,True):" in group,
            "Full range of the two triple thresholds")
    require((28,30) in triples and triples[28,30]==10 and r"usethecutoff\(10\)" in section,
            "Initial triple cutoff")
    items = list(triples.items())[1:]
    for group in (items[:6],items[6:]):
        text = "n&"+"&".join(interval(*ij) for ij,t in group)+r"\\\midrule\text{cutoff}&"
        require(text+"&".join(str(t) for ij,t in group) in section, "Triple table")
    for (a,b),v in triples.items():
        for n in range(a,b+1):
            cutoff = v if type(v) is int else (n+11)//12
            require(cutoff >= data[n][1], f"Insufficient reserve at {n}")
    limits = staircase("large/check.py","upper_s",80,999,"<","isqrt(4*n-1)",r"\floor{\sqrt{4n-1}}")
    row = "n&"+"&".join(interval(*k) for k in limits)+r"\\\midruleu&"
    require(row+"&".join(map(str,limits.values())) in tight(files["large"]), "Large table")
    for (a,b),v in limits.items():
        for n in range(a,b+1):
            cap = v if type(v) is int else isqrt(4*n-1)
            require(cap+1 >= data[n][0], f"Large transfer at {n}")

    four = tight(files["four"])
    meter = tight(read(CHECK/"four"/"meter.py").split("def prices(")[1].split("def charge_limit(")[0])
    require(r"5\lek_0\le8" in four and
            "ifk==4:returnINF" in meter and "n-1>=4*(k-2)andk<=8:" in meter,
            "Range of the optional label estimate")
    require(r"n&28\text{--}30&31\text{--}60&61\text{--}70&71\text{--}79\\\midrules_{\max}&9&13&14&15" in four,
            "Quartet table")
    code = tight(read(CHECK/"four"/"check.py"))
    require("((30,9),(60,13),(70,14),(79,15))ifn<=b" in code, "Quartet coverage")
    for n in range(28,80):
        require(data[n][0]-1 == (9 if n<=30 else 13 if n<=60 else 14 if n<=70 else 15),
                f"Quartet bridge {n}")

    star = tight(files["star"].split(r"\end{lemma}")[0])
    printed = []
    for ns,ts in re.findall(r"\\text\{end\}([&0-9]+)\\\\s_\*([&0-9]+)", star):
        printed += list(zip(map(int,ns[1:].split("&")), map(int,ts[1:].split("&")), strict=True))
    path = CHECK/"star"/"thresholds.py"
    require(tuple(printed) == literal(path,"ENDS"), "Star table")
    lo = 32
    for hi,t in printed:
        require(lo <= hi < 240 and all(t >= data[n][1] for n in range(lo,hi+1)), "Star reserve")
        lo = hi+1
    require(lo == 240 and all((2*n+2)//3 >= data[n][1] for n in range(15,32)), "Small star")
    require(r"240\text{--}299&300\text{--}499&500\text{--}999&\ge1000" in star and
            r"\sigma_*&7/50&3/25&1/10&3/40" in star, "Scaled star ranges")
    source = tight(read(path))
    require("RATIOS=((240,Q(7,50)),(300,Q(3,25)),(500,Q(1,10)),(1000,Q(3,40)))" in source,
            "Star ratio implementation")
    for n in range(240,1001):
        a,b = (7,50) if n<300 else (3,25) if n<500 else (1,10) if n<1000 else (3,40)
        require((a*(n-1)+b-1)//b >= data[n][1], f"Scaled star reserve {n}")
    # On the last range (n-1)/sqrt(n) is increasing.
    require((3*999*20)**2 >= (40*27)**2*1000, "Infinite star reserve")
    print("Omitter thresholds and reserve transfers checked.")


def proof_map(book, graph, files):
    """Give the shortest precedence list and keep every declared input visible."""
    lines = ["""# Reading order and logical dependencies

This is an index of the proof in [the article](article/main.tex).
Read a row after its inputs. A stage in the fourth column identifies
local computations. A dash means the block only uses text or previous
bounds. Stages may be executed in any order. Some are used by more
than one block.

The first table suppresses an input already required by another
input in the same row. The complete list of direct references and
additional inputs follows. These inputs include mathematical uses and
cross-references, including some expository ones. Source modules
shared by two verifiers do not by themselves give logical dependence.
The division into blocks is conservative. A reference to a local
lemma can order a whole chapter before the chapter citing it.

| Block | Argument | Read after | Local computation | TeX label |
| --- | --- | --- | --- | --- |"""]
    closures = {}

    def names(items):
        return ", ".join(b for b in book if b in items) or "—"

    for block, (label, title, _, stages) in book.items():
        indirect = set().union(*(closures[b] for b in graph[block]))
        closures[block] = graph[block] | indirect
        sources = ", ".join(f"[{s}](check/{s}/README.md)" for s in stages) or "—"
        lines.append(f"| {block} | {title} | {names(graph[block]-indirect)} | {sources} | `{label}` |")
    lines.append("""
## Three points to check when reading

1. Replacement in `lem:replace` is conditional. Before using its
   two-omitter conclusion one must establish the transversal-pair
   theorem at that order. The multiple-pair subcase is established
   first. The one-exclusive-triple test can then use that subcase.
2. In [the link calculation](article/three/links.tex), the estimate
   `three:center` is unconditional from 52. The applications before the
   pair theorem at smaller orders use only the counting rules or
   the dedicated estimate `three:shortpair`. The conclusion of
   `three:center` at 28 to 51 and the no-pair version at 20 to 27
   belong to AfterPairs.
3. The estimates for occupied triples, interval prices, coloring
   and rows close to progressions precede their applications to
   whole order ranges. In particular, using `large:near` in the
   infinite range does not require the conclusion `large:bound`.
   The estimates at a prefix starting at size six use auxiliary
   counts from the fifth-size argument. The proposition on size
   five can then use the prefix result.

## Full block inputs

These include the explicit inputs in the plan and those inferred
from the printed references. Within a block and in the mixed
arguments above, the scope and validity of each use must be checked
by a reader. No script proves the implications in the text.
""")
    for block in book:
        lines.append(f"* **{block}** — {names(graph[block])}")
    lines.append("""
## Compressed inputs

The per-file [inventory](DATA.tsv) lists both sizes in bytes.
In the first three groups a record is a certificate and a term is
one listed inequality with its multiplier. In the last group a
record is an inclusive order interval with a proof tree. Its last
column counts combinations used for direct or conditional bounds.

| Directory | Files | Bytes | Records | Terms or combinations |
| --- | ---: | ---: | ---: | ---: |""")
    data = read(ROOT / "DATA.tsv").splitlines()[1:]
    for stage, rels in expected_data().items():
        if rels:
            group = [row.split("\t") for row in data if row.startswith("check/" + stage + "/")]
            n, a, b = (sum(int(row[i]) for row in group) for i in (1, 3, 4))
            lines.append(f"| {stage} | {len(group)} | {n:,} | {a:,} | {b:,} |")
    lines.append("""
See the [replay instructions](README.md) for the arithmetic checks.
The order, table entries, references and file inventory are checked
with `review.py`. The second parser in `inventory.py` reads the four
formats independently of the mathematical code.
""")
    return "\n".join(lines)


def review_main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--log", type=Path, help="also check a saved full replay transcript")
    parser.add_argument("--write-map", action="store_true", help="maintainer mode")
    args = parser.parse_args()
    check_data()
    files, labels = articles()
    book, graph = dependencies(files, labels)
    coverage(files)
    thresholds(files)
    path = ROOT / "PROOF.md"
    wanted = proof_map(book, graph, files)
    if args.write_map:
        path.write_text(wanted, encoding="utf8", newline="\n")
    require(read(path) == wanted, "Proof guide does not agree with dependency and data checks")
    documentation(files, labels)
    print("Consistency checks passed.")
    if args.log:
        transcript(args.log)


if __name__ == "__main__":
    review_main()
