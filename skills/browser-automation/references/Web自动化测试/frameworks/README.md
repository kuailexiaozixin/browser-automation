# 框架专项（frameworks 子域索引）

针对具体前端框架的测试，只在目标项目确为该框架时取用；通用判据仍以 core / quality 等子域为准。这些文档给"框架特有操作怎么测"的判据，框架特定部分需对应项目作为验证上下文。

| 文档 | 何时读 |
|---|---|
| [react.md](react.md) | React：测 DOM 不测内部 store、context/路由/Hook/Portal/错误边界、组件测试 story |
| [vue.md](vue.md) | Vue：v-model 是标准事件（`fill`/`check`/`selectOption` 即可）、`defineModel()`、`mount` fixture + story gallery、Pinia 状态由 UI 证明 |
| [angular.md](angular.md) | Angular：避开 `_ngcontent`/`ng-reflect`，Material 用 role 定位（combobox/option/dialog），CDK overlay 无需特殊处理、harness 思想 |

三篇结构一致：判据（why，工具无关）+ 做法（how，七件套命令形态）+ 补位 + 来源标注；命令参数以工具实时帮助为准，框架特定取值现读不写死。
