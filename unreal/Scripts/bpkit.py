"""
bpkit - small helpers to build Blueprint graphs from Python with UE 5.9's BlueprintToolset.
Used by build_gameplay.py.
"""
import unreal

BT = unreal.BlueprintToolset
LOG = []


def log(m):
    LOG.append(m)
    unreal.log("bpkit: " + m)


def _norm(s):
    return str(s).replace(" ", "").lower()


class N:
    """A node with easy pin lookup."""

    def __init__(self, node, label=""):
        self.node = node
        self.label = label
        self.refresh()

    def refresh(self):
        info = BT.get_node_infos([self.node])[0]
        self.info = info
        self.ins = list(info.input_pins)
        self.outs = list(info.output_pins)

    def _find(self, pins, name, kind):
        want = _norm(name)
        for p in pins:
            if _norm(p.name) == want:
                return p
        for p in pins:
            if want in _norm(p.name):
                return p
        raise KeyError(f"{self.label}: no {kind} pin '{name}'. Have: {[str(p.name) for p in pins]}")

    def i(self, name):
        self.refresh()
        return self._find(self.ins, name, "input").pin_id

    def o(self, name):
        self.refresh()
        return self._find(self.outs, name, "output").pin_id

    def set(self, name, value):
        BT.set_pin_value(self.i(name), str(value))
        return self


class G:
    """A graph of a Blueprint."""

    def __init__(self, bp, name="EventGraph"):
        self.bp = bp
        self.g = BT.get_graph(bp, name)
        self.x = 0
        self.y = 0

    def pos(self, x=None, y=None):
        if x is None:
            self.x += 320
            x = self.x
        if y is None:
            y = self.y
        return unreal.IntPoint(int(x), int(y))

    def node(self, ref, x=None, y=None):
        n = BT.create_node(self.g, ref, self.pos(x, y))
        return N(n, ref)

    def palette(self, menu_text, owner=None, x=None, y=None):
        ms = list(BT.find_references_for_palette_entry(self.g, menu_text))
        if owner:
            ms = [m for m in ms if _norm(owner) in _norm(m.owner) or _norm(owner) in _norm(m.reference)] or ms
        if not ms:
            raise KeyError(f"no palette entry '{menu_text}'")
        return self.node(ms[0].reference, x, y)

    def find(self, query, must=None, x=None, y=None):
        ms = list(BT.find_node_references(self.g, query, None))
        if must:
            ms = [m for m in ms if must(str(m.reference))]
        if not ms:
            raise KeyError(f"no node for '{query}'")
        return self.node(ms[0].reference, x, y)

    def event(self, name, x=None, y=None):
        n = BT.add_event(self.bp, name, self.pos(x, y))
        return N(n, name)

    def get_var(self, var, x=None, y=None):
        for ref in (f"get self.{var}", f"self.{var}", f"get {var}"):
            try:
                return self.node(ref, x, y)
            except Exception:
                pass
        return self.find(var, lambda r: var in r and not r.startswith("set"), x, y)

    def set_var(self, var, x=None, y=None):
        return self.node(f"set self.{var}", x, y)


def link(a, a_out, b, b_in):
    BT.connect_pins(a.o(a_out), b.i(b_in))


def chain(*nodes):
    """Wire exec pins: then -> execute, along the list."""
    for a, b in zip(nodes, nodes[1:]):
        out = "then"
        if isinstance(a, tuple):
            a, out = a
        if isinstance(b, tuple):
            b = b[0]
        BT.connect_pins(a.o(out), b.i("execute"))


def compile_bp(bp):
    try:
        msgs = list(BT.compile_blueprint(bp, False))
    except Exception as e:
        msgs = [f"Error: {e}"]
    for m in msgs:
        log(f"compile {bp.get_name()}: {m}")
    unreal.EditorAssetLibrary.save_loaded_asset(bp)
    return msgs
