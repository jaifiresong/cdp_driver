"""Minimal browser automation via raw CDP — open, snapshot, click, fill."""
import asyncio
import json



class Browser:
    def __init__(self, host: str = '127.0.0.1', port: int = 9222):
        self._host = host
        self._port = port
        self._cdp: CDPClient | None = None
        self._target_id: str = ''
        self._refs: dict[str, tuple[int, str]] = {}


    # ── navigation ──




    # ── snapshot ──

    # ── interaction ──


    async def fill(self, ref: str, text: str):
        obj_id = await self._object_id(ref)
        escaped = json.dumps(text)
        await self._cdp.send('Runtime.callFunctionOn', {
            'functionDeclaration': (
                f'function(){{'
                f'this.focus();'
                f'this.value="";'
                f'if(this.tagName=="SELECT"){{'
                f'  for(let o of this.options)if(o.text.includes({escaped})){{o.selected=true;break}}'
                f'  this.dispatchEvent(new Event("change",{{bubbles:true}}));'
                f'}}else{{'
                f'  this.value={escaped};'
                f'  this.dispatchEvent(new Event("input",{{bubbles:true}}));'
                f'  this.dispatchEvent(new Event("change",{{bubbles:true}}));'
                f'}}'
            ),
            'objectId': obj_id,
        })

    async def type(self, ref: str, text: str):
        await self.fill(ref, text)



    # ── scroll ──

    async def scroll(self, direction: str = 'down', amount: float = 1440,
                     ref: str | None = None):
        """按方向滚动页面或指定元素，循环直到达到 amount 或到达边界。

        循环在一次 JS 调用内完成，直接赋值 scrollTop/scrollLeft 同步生效，
        当场比较判断是否到边界（无进展）或达目标。
        """
        signs = {'up': -1, 'down': 1, 'left': -1, 'right': 1}
        if direction not in signs:
            raise ValueError(f'未知方向: {direction}')
        horiz = direction in ('left', 'right')
        sign = signs[direction]
        axis = 'scrollLeft' if horiz else 'scrollTop'
        step = max(int(amount / 12), 60)
        target = int(amount)
        el = 'this' if ref else 'document.scrollingElement'
        body = (
            f'const el={el},s=el.{axis};'
            f'for(let i=0;i<100;i++){{'
            f'const b=el.{axis};'
            f'el.{axis}+={sign}*{step};'
            f'if(el.{axis}===b||Math.abs(el.{axis}-s)>={target})break;'
            f'}}'
        )
        if ref:
            obj_id = await self._object_id(ref)
            await self._cdp.send('Runtime.callFunctionOn', {
                'functionDeclaration': f'function(){{{body}}}',
                'objectId': obj_id,
            })
        else:
            await self.evaluate(f'(()=>{{{body}}})()')

    async def scroll_to_bottom(self):
        """滚动页面到底部。"""
        await self.evaluate('window.scrollTo(0, document.body.scrollHeight)')

    async def scroll_into_view(self, ref: str):
        """将指定元素滚动到可视区域中央。

        Args:
            ref: 快照中的元素引用（例如 @e1）。
        """
        obj_id = await self._object_id(ref)
        await self._cdp.send('Runtime.callFunctionOn', {
            'functionDeclaration': (
                'function(){'
                'this.scrollIntoView({block:"center",inline:"center",behavior:"instant"});'
                '}'
            ),
            'objectId': obj_id,
        })

    # ── read ──



    async def close(self):
        if self._cdp:
            await self._cdp.close()


if __name__ == '__main__':
    ...
