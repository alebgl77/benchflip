"""Row-free review of a binary leaderboard under at most one omission per group.

The relevant uncertainty is an independent Boolean cell for each (rival, group).
All statements are conditional on the truth of the supplied aggregate counts.
"""
from collections import Counter
from copy import deepcopy

from .table import require, label

FORMAT = "one-ticket/1"
MAX_CELLS = 500_000


def _shape(value, fields):
    require(isinstance(value, dict) and value.keys() == set(fields.split()),
            "unexpected object fields, expected " + fields)


def _name(value):
    require(len(label(value)) <= 160, "public labels must contain at most 160 characters")
    return value


def _parse(packet):
    _shape(packet, "format budget systems groups answers")
    require(packet["format"] == FORMAT, "incorrect format")
    names, groups = packet["systems"], packet["groups"]
    require(isinstance(names,list) and 2 <= len(names) <= 256 and
            len(set(map(_name,names))) == len(names), "invalid or duplicate system labels")
    require(isinstance(groups,list) and 1 <= len(groups) <= 5000 and
            len(groups)*len(names) <= MAX_CELLS, "invalid number of groups or score cells")
    by_name = {}
    for g in groups:
        _shape(g,"name rows passes")
        key = _name(g["name"])
        require(key not in by_name, "duplicate group")
        n, scores = g["rows"], g["passes"]
        require(type(n) is int and 1 <= n <= 10**9, "invalid group size")
        require(isinstance(scores,list) and len(scores)==len(names) and
                all(type(s) is int and 0 <= s <= n for s in scores), "invalid success counts")
        by_name[key] = g
    size = sum(g["rows"] for g in groups)
    require(size <= 10**9 and type(packet["budget"]) is int and
            0 <= packet["budget"] < size, "need 0 <= budget < rows <= 1 billion")
    totals = list(map(sum,zip(*(g["passes"] for g in groups))))
    order = sorted(range(len(names)),key=lambda i:-totals[i])
    top = order[0]
    require(totals[top] != totals[order[1]], "original leaderboard has no unique winner")
    answers = packet["answers"]
    require(isinstance(answers,list) and len(answers) <= len(groups)*(len(names)-1),
            "invalid number of answers")
    cols = {s:i for i,s in enumerate(names)}
    bits = {}
    for a in answers:
        _shape(a,"group rival yes")
        key, name = _name(a["group"]), _name(a["rival"])
        require(key in by_name and name in cols and cols[name]!=top, "unknown group or rival")
        require(type(a["yes"]) is bool and (key,name) not in bits, "duplicate or nonboolean answer")
        g = by_name[key]
        left, right = g["passes"][top], g["passes"][cols[name]]
        require(0 < left <= right < g["rows"], "answer must concern an initially undecided cell")
        bits[key,name] = a["yes"]
    return size, totals, order, bits, by_name


def evaluate(packet):
    """Check the public implication without any original row, model or task identifier."""
    rows, totals, order, bits, groups = _parse(packet)
    top = order[0]
    names = packet["systems"]
    question = None
    results = []
    for j in order[1:]:
        rival = names[j]
        guaranteed, possible, unknown = [], [], []
        for key, g in groups.items():
            a,b = g["passes"][top], g["passes"][j]
            yes = bits.get((key,rival))
            if a > b or yes is True:
                guaranteed.append(key)
                possible.append(key)
            elif a and b < g["rows"] and yes is None:
                possible.append(key)
                unknown.append(key)
        margin = totals[top] - totals[j]
        threshold = margin + 1
        if min(packet["budget"],len(possible)) < threshold:
            state = "stable"
        elif len(guaranteed) >= threshold:
            state = "vulnerable"
        else:
            state = "undetermined"
            if question is None:
                key = max(unknown,key=lambda k:groups[k]["rows"])
                question = dict(group=key,rival=rival)
        results.append(dict(name=rival,margin=margin,threshold=threshold,
                            lower=len(guaranteed),upper=len(possible),status=state,
                            guaranteed=guaranteed,possible=possible))
    states = {r["status"] for r in results}
    status = ("vulnerable" if "vulnerable" in states else
              "undetermined" if "undetermined" in states else "stable")
    return dict(status=status,leader=names[top],rows=rows,groups=len(groups),
                rivals=results,question=question if status=="undetermined" else None,
                answers=len(bits))


def publish(table, budget):
    require(table.has_group, "the one-per-group rule requires an explicit group column")
    require(table.binary, "review packets require binary scores and higher is better")
    require(2 <= len(table.names) <= 256 and len(set(table.groups)) <= 5000 and
            len(set(table.groups))*len(table.names) <= MAX_CELLS, "table exceeds packet limits")
    sizes = Counter(table.groups)
    cols = [Counter(g for g,x in zip(table.groups,col) if x) for col in table.columns]
    packet = dict(format=FORMAT,budget=budget,systems=list(table.names),answers=[],
                  groups=[dict(name=g,rows=n,passes=[c[g] for c in cols]) for g,n in sizes.items()])
    _parse(packet)
    return packet


def _facts(table, leader):
    col = table.columns[table.names.index(leader)]
    return {name:{group for group,a,b in zip(table.groups,col,other) if a and not b}
            for name,other in zip(table.names,table.columns) if name != leader}


def _match(table, packet):
    report = evaluate(packet)
    expected = publish(table,packet["budget"])
    require(expected == dict(packet,answers=[]), "aggregate counts or order differ from source")
    facts = _facts(table, report["leader"])
    for a in packet["answers"]:
        require(a["yes"] == (a["group"] in facts[a["rival"]]), "incorrect answer for source")
    return report, facts


def answer(table, packet):
    report,facts = _match(table,packet)
    q = report["question"]
    require(q is not None,"question already settled")
    out = deepcopy(packet)
    out["answers"].append(dict(q,yes=q["group"] in facts[q["rival"]]))
    return out


def _active(report):
    return [r for r in report["rivals"] if r["status"]=="undetermined"]


def cost(packet):
    """Worst case for future single-cell queries. Current answer count excluded."""
    r = evaluate(packet)
    unresolved = _active(r) if r["status"]=="undetermined" else []
    extreme = sum(g["rows"] for g in packet["groups"] for v in g["passes"]
                  if v in (0,g["rows"]))
    return dict(worst_case_remaining=sum(a["upper"]-a["lower"] for a in unresolved),
                cells_forced_by_extreme_totals=extreme,
                singleton_groups=sum(g["rows"]==1 for g in packet["groups"]))


def complete(table, budget, *, hindsight=False):
    """Construct either the canonical transcript or the cheapest retrospective one.

    The latter may reveal information through the chosen locations. Its cost
    counts named predicates, not bytes, and is never a blind query complexity.
    """
    packet = publish(table,budget)
    r = evaluate(packet)
    if r["status"] != "undetermined":
        return packet
    facts = _facts(table,r["leader"])
    sizes = {g["name"]:g["rows"] for g in packet["groups"]}
    positive, negative = [], []
    for c in _active(r):
        forced = set(c["guaranteed"])
        cells = sorted((g for g in c["possible"] if g not in forced),key=lambda g:-sizes[g])
        need = c["threshold"]-c["lower"]
        reject = len(cells)-need+1
        yes, no = [], []
        for g in cells:
            value = g in facts[c["name"]]
            item = dict(group=g,rival=c["name"],yes=value)
            (yes if value else no).append(item)
            if not hindsight:
                packet["answers"].append(item)
            if len(yes)==need:
                if not hindsight:
                    return packet
                positive.append(yes)
                break
            if len(no)==reject:
                negative.extend(no)
                break
    if hindsight:
        packet["answers"] = min(positive,key=len) if positive else negative
    return packet


def check_source(table, packet):
    report,_ = _match(table,packet)
    return dict(matches=True,status=report["status"],rows=report["rows"],
                answers=report["answers"])


def twins(packet):
    """Construct two anonymous score matrices at Hamming distance two.

    Row order within a group is arbitrary. No real row identifiers are loaded.
    """
    report = evaluate(packet)
    require(report["status"]=="undetermined", "opposite verdicts require an undecided packet")
    require(report["rows"]*len(packet["systems"]) <= 1_000_000,
            "explicit synthetic tables limited to one million outcomes")
    pivot = report["question"]
    target = next(r for r in report["rivals"] if r["name"] == pivot["rival"])
    needed = target["threshold"] - 1 - target["lower"]
    fixed = set(target["guaranteed"]) | {pivot["group"]}
    extra = [g for g in target["possible"] if g not in fixed][:needed]
    require(len(extra) == needed, "not enough free cells")
    names = packet["systems"]
    index = {s:i for i,s in enumerate(names)}
    rival = index[pivot["rival"]]
    yes = {(a["group"],index[a["rival"]]) for a in packet["answers"] if a["yes"]}
    yes.update((g,rival) for g in extra)
    groups = []
    for group in packet["groups"]:
        key, n, totals = group["name"],group["rows"],group["passes"]
        # Columns have their successes at the start. A positive answer swaps
        # one rival success inside the leader's prefix with an outside miss.
        columns = [bytearray(b"1"*v+b"0"*(n-v)) for v in totals]
        for j,b in enumerate(totals):
            if (key,j) in yes:
                columns[j][0],columns[j][b] = 48,49
        first = [bytes(bits).decode("ascii") for bits in zip(*columns)]
        second = first.copy()
        if key == pivot["group"]:
            offset = totals[rival]
            for i,bit in ((0,"0"),(offset,"1")):
                line = first[i]
                second[i] = line[:rival]+bit+line[rival+1:]
        groups.append(dict(name=key, stable=first, vulnerable=second))
    return dict(synthetic=True, systems=names.copy(), groups=groups, pivot=pivot,
                budget=packet["budget"], changed_cells=2)


def _text(s):
    return "".join(c if c.isalnum() or c in " .-" else f"&#{ord(c)};" for c in s)


def markdown(packet):
    report = evaluate(packet)
    info = cost(packet)
    msg = {"vulnerable":"A strict overtake is possible", "stable":"No strict overtake is possible",
           "undetermined":"The supplied counts do not decide the claim"}[report["status"]]
    rows = [f"### One Ticket - {msg}","",
            f"Leader **{_text(report['leader'])}** / {report['rows']} tasks / {report['groups']} groups.",
            f"At most {packet['budget']} removals, at most one per group. A tie does not count.",
            "", "| Rival | Lead | Needed | Guaranteed groups | Possible groups | Status |",
            "| --- | ---: | ---: | ---: | ---: | --- |"]
    for c in report["rivals"]:
        rows.append(f"| {_text(c['name'])} | {c['margin']} | {c['threshold']} | "
                    f"{c['lower']} | {c['upper']} | {c['status']} |")
    if report["question"]:
        q = report["question"]
        rows.extend(["",f"In **{_text(q['group'])}**, did the leader solve any case missed by "
                         f"**{_text(q['rival'])}**?"])
    rows.extend(["",f"Supplied answers {report['answers']}. "
                 f"Up to {info['worst_case_remaining']} further answers may be needed.",
                 "",f"Conditional on the publisher's counts. If group membership is known, extreme "
                 f"group totals alone fix {info['cells_forced_by_extreme_totals']} individual outcomes.",
                 "No claim about the probability of a reversal or the quality of the original grading."])
    return "\n".join(rows)+"\n"
