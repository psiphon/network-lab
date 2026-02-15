import os
import json
from jinja2 import Template

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), 'prompt_templates.json')


def render_template(key: str, **context) -> str:
    try:
        with open(TEMPLATE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
            tpl = data.get(key)
            if not tpl:
                return None
            t = Template(tpl)
            return t.render(**context)
    except Exception:
        return None
