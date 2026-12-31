"""Keep widget values when the user leaves a page and returns.

Streamlit forgets widgets that are not drawn. Each value is remembered and passed back as the
widget's default when it is drawn again. A remembered value is dropped if the code's own default
(or an editor's input data) has changed, so loading a scenario is never overridden by old input.
"""
import functools, inspect, streamlit as st
from streamlit.delta_generator import DeltaGenerator

WIDGETS = {"selectbox": "index", "radio": "index", "multiselect": "default", "slider": "value", "select_slider": "value",
    "text_input": "value", "text_area": "value", "number_input": "value", "checkbox": "value", "toggle": "value", "data_editor": "data"}
SKIP = ("pref_", "jump", "chat", "FormSubmitter")

def recall(key):
    item = st.session_state.get("kept", {}).get(key)
    return item[1] if item else None

def clear():
    for k in ("kept", "mount"): st.session_state.pop(k, None)

def _wrap(name, param, original):
    signature = inspect.signature(original)
    @functools.wraps(original)
    def widget(self, *args, **kwargs):
        bound = signature.bind(self, *args, **kwargs)
        a = bound.arguments
        user_key = a.get("key")
        label = "" if name == "data_editor" else str(a.get("label"))
        if str(user_key or label).startswith(SKIP) or label == "Dark mode": return original(self, *args, **kwargs)
        base = user_key or f"w|{st.session_state.get('page')}|{name}|{label}"
        if name == "data_editor": sig = a["data"].to_csv(index=False)
        else: sig = repr(a.get(param))
        kept = st.session_state.setdefault("kept", {})
        mount = st.session_state.setdefault("mount", {})
        # As without a key: a new default or option list makes a new widget
        key = user_key or f"{base}|{hash((sig, repr(list(a['options'])) if 'options' in a else ''))}"
        a["key"] = key
        if key not in st.session_state:  # freshly drawn
            mount[key] = kept[base] if base in kept and kept[base][0] == sig else None
        saved = mount.get(key)
        # Widgets whose value the code sets itself (user key already in state) are left alone
        if saved and saved[0] == sig and not (user_key and user_key in st.session_state and name != "data_editor"):
            value, options = saved[1], list(a["options"]) if "options" in a else None
            if name in ("selectbox", "radio"):
                if value in options: a[param] = options.index(value)
                elif value is None: a[param] = None
            elif name == "multiselect": a[param] = [v for v in value if v in options]
            elif name == "select_slider":
                if value in options: a[param] = value
            else: a[param] = value
        result = original(*bound.args, **bound.kwargs)
        kept[base] = (sig, result)
        return result
    return widget

def install():
    if getattr(DeltaGenerator, "_orgtwin_state", False): return
    for name, param in WIDGETS.items():
        patched = _wrap(name, param, getattr(DeltaGenerator, name))
        setattr(DeltaGenerator, name, patched)
        setattr(st, name, patched.__get__(st._main))
    DeltaGenerator._orgtwin_state = True
