# Screenshot element rect

```js
function() {
    // 获取元素视口坐标和尺寸用于截图裁剪
    var rect = this.getBoundingClientRect();
    return {
        x: rect.left,
        y: rect.top,
        width: rect.width,
        height: rect.height
    };
}
```
