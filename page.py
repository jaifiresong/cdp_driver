import asyncio
import json
import os
import random
import re

from connection import CDPConnection

_INTERACTIVE_ROLES = frozenset({
    'link', 'button', 'textbox', 'combobox', 'checkbox',
    'listbox', 'menuitem', 'tab', 'switch', 'searchbox',
    'spinbutton', 'radio', 'menuitemcheckbox', 'menuitemradio',
    'option', 'slider', 'toggle',
})


def resolve_js_code(action, **kwargs):
    path = os.path.join(os.path.dirname(__file__), 'js_code_template', f"{action}.md")
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read()
    arr = re.findall(r'```(js)?([\w\W]+?)```', txt)
    txt = re.sub(r'\s+', ' ', arr[0][1]).strip()
    for k, v in kwargs.items():
        txt = txt.replace(f"___{k}___", json.dumps(v, ensure_ascii=False))
    return txt


class Page:
    """页面层连接：操作单个 tab"""

    def __init__(self, conn: CDPConnection, target_id: str):
        self._conn = conn
        self._target_id = target_id
        self._refs: dict[str, tuple[int, str]] = {}

    @property
    def target_id(self) -> str:
        return self._target_id

    async def send(self, method: str, params: dict | None = None) -> dict:
        """透传底层 CDP 命令"""
        return await self._conn.send(method, params)

    async def close(self):
        await self._conn.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def navigate(self, url: str) -> dict:
        return await self._conn.send('Page.navigate', {'url': url})

    async def evaluate(self, js_code: str):
        result = await self._conn.send('Runtime.evaluate', {
            'expression': js_code,
            'returnByValue': True,
        })
        exc = result.get('exceptionDetails')
        if exc:
            raise RuntimeError(
                str(exc.get('exception', {}).get('description', exc.get('text', '')))
            )
        return result.get('result', {}).get('value')

    async def title(self) -> str:
        return (await self.evaluate('document.title')) or ''

    async def url(self) -> str:
        return (await self.evaluate('document.URL')) or ''

    async def resolve_object_id(self, ref: str) -> str:
        if ref not in self._refs:
            raise KeyError(f'Unknown ref {ref}')
        backend_id, obj_id = self._refs[ref]
        if obj_id:
            return obj_id
        result = await self._conn.send('DOM.resolveNode', {'backendNodeId': backend_id})
        obj_id = result['object']['objectId']
        self._refs[ref] = (backend_id, obj_id)
        return obj_id

    async def extract_ax_tree(self) -> dict:
        await self._conn.send('Accessibility.enable')
        nodes = await self._conn.send('Accessibility.getFullAXTree')
        return nodes

    async def snapshot(self) -> str:
        self._refs.clear()
        nodes = await self.extract_ax_tree()
        ax_nodes = nodes.get('nodes', [])
        lines: list[str] = []
        ref_idx = 0

        for node in ax_nodes:
            role_val = node.get('role', {})
            role = role_val.get('value', '').lower() if isinstance(role_val, dict) else ''
            if not role or role not in _INTERACTIVE_ROLES:
                continue
            backend_id = node.get('backendDOMNodeId')
            if node.get('ignored') or not backend_id:
                continue

            ref_idx += 1
            ref = f'@e{ref_idx}'
            self._refs[ref] = (backend_id, '')

            name = (node.get('name') or {}).get('value', '') \
                if isinstance(node.get('name'), dict) else ''
            if not name:
                name = (node.get('value') or {}).get('value', '') \
                    if isinstance(node.get('value'), dict) else ''

            props = {}
            for p in node.get('properties') or []:
                v = p.get('value', {})
                props[p.get('name', '')] = v.get('value', '') if isinstance(v, dict) else ''

            line = f'{ref} [{role}]'
            tag = props.get('htmlTag', '').lower()
            if tag:
                line += f' <{tag}>'
            if name:
                line += f' "{str(name)[:80]}"'
            url_prop = props.get('url', '')
            if url_prop and not url_prop.startswith('javascript:'):
                line += f' → {url_prop[:80]}'
            placeholder = props.get('placeholder', '')
            if placeholder:
                line += f' placeholder="{str(placeholder)[:40]}"'
            if props.get('checked'):
                line += ' (checked)'
            lines.append(line)

        return '\n'.join(lines) if lines else '(no interactive elements)'

    async def click(self, ref: str):
        obj_id = await self.resolve_object_id(ref)
        js_code = await asyncio.to_thread(resolve_js_code, 'click')
        params = {
            'objectId': obj_id,
            'functionDeclaration': js_code,
        }
        await self._conn.send('Runtime.callFunctionOn', params)

    async def scroll(self, ref: str | None = None, distance: int | None = None):
        """模拟真人滚轮滚动。ref: 滚到元素中心; distance: 滚动指定px; 都不传: 向下翻一屏"""
        if ref is not None:
            obj_id = await self.resolve_object_id(ref)
            js_code = await asyncio.to_thread(resolve_js_code, 'scroll')
            result = await self._conn.send('Runtime.callFunctionOn', {
                'objectId': obj_id,
                'functionDeclaration': js_code,
                'returnByValue': True,
            })
            pos = result.get('result', {}).get('value', {})
            center_x = pos.get('x', 0)
            target_y = pos.get('y', 0)

            vp = await self.evaluate('({w: innerWidth, h: innerHeight})')
            vp_h = vp.get('h', 800)
            center_y = vp_h / 2
            total_dy = target_y - center_y
            if abs(total_dy) < 10:
                return
        else:
            vp = await self.evaluate('({w: innerWidth, h: innerHeight})')
            vp_w = vp.get('w', 1200)
            vp_h = vp.get('h', 800)
            center_x = vp_w / 2
            center_y = vp_h / 2
            if distance is not None:
                if distance == 0:
                    return
                total_dy = distance
            else:
                total_dy = random.randint(int(vp_h * 0.6), int(vp_h * 0.9))

        sign = 1 if total_dy > 0 else -1
        target = abs(total_dy)
        accumulated = 0.0

        while accumulated < target:
            remaining = max(target - accumulated, 1)
            base_step = random.randint(30, 80)
            step = min(base_step, remaining * 1.05)
            dy = sign * step * random.uniform(0.92, 1.08)

            await self._conn.send('Input.dispatchMouseEvent', {
                'type': 'mouseWheel',
                'x': center_x,
                'y': center_y,
                'deltaX': 0,
                'deltaY': round(dy, 1),
                'modifiers': 0,
                'button': 'none',
                'buttons': 0,
                'pointerType': 'mouse',
            })
            accumulated += abs(dy)

            progress = accumulated / target
            if progress < 0.15 or progress > 0.85:
                delay = random.uniform(0.025, 0.06)
            else:
                delay = random.uniform(0.01, 0.03)
            await asyncio.sleep(delay)

    async def fill(self, ref: str, text: str):
        obj_id = await self.resolve_object_id(ref)
        js_code = await asyncio.to_thread(resolve_js_code, 'fill', value=text)
        params = {
            'objectId': obj_id,
            'functionDeclaration': js_code,
        }
        await self._conn.send('Runtime.callFunctionOn', params)


if __name__ == '__main__':
    async def main():
        js_code = await asyncio.to_thread(resolve_js_code, 'fill', value=333333)
        print(js_code)


    asyncio.run(main())
