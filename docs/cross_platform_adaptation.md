# Cross-Platform Adaptation Plan



## Which platforms

For this product, "cross-platform" realistically means three targets:

1. **Desktop web** — ops staff reviewing the map/stats/logs (今天已经做的 OpsDashboard + MapView), wide screens, mouse/keyboard.
2. **Mobile web / native app** — merchants filling out the onboarding wizard, most likely on a phone, touch input, narrow screens, less reliable network.
3. **WeChat Mini Program** — a very common channel for B端 merchant onboarding in China; many merchants already interact with platforms primarily through WeChat rather than a standalone app or browser.

> **目标平台**
>
> 对这个产品来说,"跨端"现实地说就是这3个目标：
> 1. **桌面端 web**——运营人员看地图/统计/日志（今天已经做好的 OpsDashboard + MapView），宽屏、鼠标键盘操作。
> 2. **手机端 web / 原生App**——商户填入驻向导，大概率是用手机，触屏操作、屏幕窄、网络不太稳定。
> 3. **微信小程序**——国内B端商户入驻很常见的一个渠道；很多商户本来就习惯通过微信跟平台交互，而不是单独装一个App或者打开浏览器。

## Why MVVM makes this tractable

The MVVM split chosen for the frontend ([docs/plan.md](plan.md)) already separates "what the UI looks like" (View) from "what the app does" (ViewModel: state, validation, debounce/cache, API calls) and "what the data is" (Model: types, the `api.ts` client). None of the ViewModel or Model code in this project touches the DOM, a browser API, or any web-only primitive — `useOnboarding`, `useReports`, `useOpsDashboard`, `useClusters` are plain React hooks built from `useState`/`useCallback`/`fetch`, all of which exist (or have direct equivalents) outside the browser too. That's the leverage point: porting to a new platform means rewriting the View layer, not re-deriving the business logic.

> **为什么 MVVM 让这件事变得可行**
>
> 前端选用的 MVVM 架构已经把"界面长什么样"（View）、"逻辑怎么跑"（ViewModel：状态、校验、防抖/缓存、调接口）、"数据是什么"（Model：类型定义、`api.ts` 客户端）三者分开了。这个项目里 ViewModel 和 Model 的代码完全没有碰过 DOM、浏览器 API 或任何只在网页里才有的东西——`useOnboarding`、`useReports`、`useOpsDashboard`、`useClusters` 都只是普通的 React hook，靠 `useState`/`useCallback`/`fetch` 搭出来的，这几个东西在浏览器之外也都存在（或者有直接对应的替代品）。这就是杠杆所在：换平台意味着重写 View 层，不需要把业务逻辑重新想一遍。

## What's reused vs. rewritten per platform

| Layer | Desktop/mobile web | React Native (native app) | WeChat Mini Program |
|---|---|---|---|
| Model (`models/*.ts` — types, `api.ts`) | as-is | as-is (`fetch` is built into RN) | needs a thin adapter: swap `fetch` for `wx.request` inside `api.ts`'s `request()` helper only — call sites don't change |
| ViewModel (`viewmodels/*.ts` — hooks) | as-is | as-is — hooks have no DOM dependency | mostly as-is, but Mini Program doesn't use React; logic needs porting to Mini Program's own data/event model (this is the one place where "reuse" breaks down, since Mini Program isn't React) |
| View (`views/*.tsx`) | responsive CSS (see below) | rewritten with RN components (`View`/`Text`/`TouchableOpacity` instead of `div`/`button`), navigation via React Navigation instead of `react-router-dom` | rewritten in WXML/WXSS, navigation via Mini Program's own router |
| Map (`MapView.tsx`, `react-leaflet`) | as-is | swap to `react-native-maps` (no DOM/Leaflet on native) | swap to Mini Program's built-in `<map>` component |

> **每一层在各平台上是复用还是重写**
>
> - **Model**（类型定义、`api.ts`）：web 上原样用；React Native 上原样用（RN 自带 `fetch`）；小程序需要一个很薄的适配层——只在 `api.ts` 的 `request()` 这一个函数内部把 `fetch` 换成 `wx.request`，其他调用的地方（`api.submitMerchantInfo` 等）完全不用动。
> - **ViewModel**（hooks）：web、React Native 上都原样用，因为 hooks 完全不依赖 DOM；小程序基本逃不过重写，因为小程序不是 React，这部分逻辑要搬到小程序自己的"数据+事件"模型里——这是唯一一个"复用"会失效的地方，因为小程序压根不是 React 环境。
> - **View**（页面组件）：web 上靠响应式 CSS（见下文）；React Native 要把 HTML 元素换成 RN 的组件（`<div>`/`<button>` 换成 `<View>`/`<Text>`/`<TouchableOpacity>`），路由从 `react-router-dom` 换成 React Navigation；小程序要用 WXML/WXSS 重写，路由用小程序自己的。
> - **地图**（`MapView.tsx`、`react-leaflet`）：web 上原样用；React Native 换成 `react-native-maps`（原生端没有 DOM，跑不了 Leaflet）；小程序换成自带的 `<map>` 组件。

## Desktop ↔ mobile web (the easy case)

Same React app, same bundle, no separate codebase. Two concrete adjustments:

- **Layout**: the onboarding wizard's form steps and the Ops Dashboard's tables need responsive breakpoints (stack fields vertically, collapse tables into cards below ~600px) — pure CSS, no logic change.
- **Map interaction**: Leaflet already handles touch gestures (pinch-zoom, drag) out of the box, so `MapView.tsx`/`useClusters.ts` need no changes; only the surrounding page chrome (nav bar, padding) needs to adapt to a narrow viewport.
- **Network**: mobile networks are flakier — the existing debounce (300ms) and in-memory cluster cache in `useClusters.ts` already reduce request volume, which matters more on mobile than desktop. Worth adding a basic retry-once-on-failure for the form submission calls, since a flaky connection dropping a merchant's onboarding submission is a worse experience on mobile than desktop.

> **桌面端 ↔ 手机端 web（最简单的情况）**
>
> 同一个 React 应用、同一份打包产物，不需要拆成两套代码。只需要两个具体调整：
> - **布局**：入驻向导的表单步骤、运营后台的表格，需要加响应式断点（字段改成竖排、表格在小于约600px宽度时折叠成卡片）——纯 CSS 调整，逻辑不用改。
> - **地图交互**：Leaflet 本身就自带触屏手势支持（双指缩放、拖动），所以 `MapView.tsx`/`useClusters.ts` 完全不用改；只有页面外层的导航栏/留白需要适配窄屏。
> - **网络**：手机网络更不稳定——`useClusters.ts` 里已经有的防抖（300ms）和内存聚合缓存，本身就能减少请求量，这一点在手机上比桌面上更重要。值得给表单提交加一个"失败自动重试一次"的逻辑，因为手机上网络抖动导致商户入驻提交丢失，体验比桌面端更糟。

## Native app (React Native)

- Largest reuse: all of `models/` and `viewmodels/` ports with no changes (RN ships `fetch`, hooks are plain React).
- Rewrite `views/`: swap HTML elements for RN primitives, swap `react-router-dom` for React Navigation, swap `react-leaflet` for `react-native-maps`.
- New concern not present on web: app permissions (location access for "use my current location" instead of typing lat/lng manually), and offline handling (RN apps are expected to handle no-connectivity more gracefully than a website — e.g. queue a submission and retry when back online, rather than just showing an error).

> **原生App（React Native）**
>
> - 复用最多：`models/` 和 `viewmodels/` 整个原样搬过去（RN 自带 `fetch`，hooks 就是普通 React）。
> - 重写 `views/`：HTML 元素换成 RN 组件，`react-router-dom` 换成 React Navigation，`react-leaflet` 换成 `react-native-maps`。
> - 网页上不存在的新问题：App 权限（比如用"获取我的当前位置"代替手动输入 lat/lng,需要定位权限）、离线处理（原生App通常被期望比网页更优雅地处理断网——比如把提交先排队存起来,联网后自动重试,而不是直接报错给用户看）。

## WeChat Mini Program

- Least reuse, because Mini Program isn't React — the View layer and the hook-based ViewModel layer both need to be re-expressed in Mini Program's component/data model. The actual business rules (what counts as valid input, what the aggregation request shape is, what the success/failure logging contract is) carry over conceptually, just not as copy-paste code.
- `api.ts`'s `request()` helper is the one piece of `Model` code that needs an actual code change (swap `fetch` for `wx.request`), since Mini Program doesn't have `fetch`. Every call site (`api.submitMerchantInfo`, etc.) stays untouched as long as that one helper's signature doesn't change.
- Map: use Mini Program's native `<map>` component instead of Leaflet; the clustering data contract (`GET /api/site-applications/clusters` returning `{lat, lng, count}[]`) is unchanged — only how those points get rendered differs.

> **微信小程序**
>
> - 复用最少，因为小程序不是 React——View 层和基于 hooks 的 ViewModel 层都得用小程序自己的组件/数据模型重新表达一遍。但实际的业务规则（什么算合法输入、聚合请求的格式、成功/失败日志怎么记）这些"设计"是可以照搬过去的概念，只是代码层面没法直接复制粘贴。
> - `api.ts` 的 `request()` 函数是 Model 层唯一需要真正改代码的地方（把 `fetch` 换成 `wx.request`），因为小程序没有 `fetch`。只要这一个函数的签名不变，其他调用它的地方（`api.submitMerchantInfo` 等）完全不用动。
> - 地图：用小程序自带的 `<map>` 组件代替 Leaflet；聚合接口的数据格式（`GET /api/site-applications/clusters` 返回 `{lat, lng, count}[]`）不变，只是渲染这些点的方式不同。

## Summary

The backend API contract (REST + JSON, the `/api/site-applications/clusters` shape, the validation/logging behavior) is already platform-agnostic and needs zero changes for any of these targets. The frontend's MVVM split means React Native and mobile web reuse nearly everything except the View layer; WeChat Mini Program reuses the *design* (data shapes, validation rules, request contracts) but not the code, since it isn't a React environment.

> **小结**
>
> 后端的 API 约定（REST + JSON、`/api/site-applications/clusters` 的数据格式、校验/日志逻辑）本身就跟平台无关，这几个目标平台都不需要改后端。前端的 MVVM 拆分意味着 React Native 和手机端 web 几乎能复用除 View 层之外的所有东西；微信小程序复用的是**设计**（数据结构、校验规则、请求约定），不是代码，因为它根本不是 React 环境。
