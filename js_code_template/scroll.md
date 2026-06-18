滚动元素到可视区域
```js
function () {
    // 将元素滚动到视口中央，instant 即时跳转，不使用平滑动画
    this.scrollIntoView({ block: 'center', behavior: 'instant' });
}
```
