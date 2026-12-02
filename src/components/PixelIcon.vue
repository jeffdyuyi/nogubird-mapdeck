<template>
  <svg
    class="pixel-icon"
    :width="size"
    :height="size"
    viewBox="0 0 16 16"
    fill="none"
    shape-rendering="crispEdges"
    aria-hidden="true"
  >
    <!-- 地图 / Map -->
    <template v-if="name === 'map'">
      <path d="M1 3h4v1h2v1h4V4h4v9h-4v-1H7v1H5v-1H1V3z" fill="currentColor" opacity="0.2"/>
      <path d="M1 2h4v1h2v1h4V3h4v11h-4v-1H7v1H5v-1H1V2zm1 1v9h3v1h2v-1h4v1h3V4h-3v1H7V4H5V3H2z" fill="currentColor"/>
      <path d="M5 3h1v10H5V3zm5 1h1v9h-1V4z" fill="currentColor" opacity="0.5"/>
      <rect x="3" y="6" width="1" height="1" fill="currentColor"/>
      <rect x="8" y="8" width="1" height="1" fill="currentColor"/>
      <rect x="12" y="7" width="1" height="1" fill="currentColor"/>
    </template>

    <!-- 搜索 / Search -->
    <template v-else-if="name === 'search'">
      <path d="M4 2h5v1h1v1h1v5h-1v1H9v1H4v-1H3V9H2V4h1V3h1V2zm1 2v1H4v3h1v1h3V8h1V5H8V4H5z" fill="currentColor"/>
      <path d="M10 10h2v1h1v1h1v2h-2v-1h-1v-1h-1v-2z" fill="currentColor"/>
    </template>

    <!-- 关闭 / Close -->
    <template v-else-if="name === 'close'">
      <path d="M3 3h2v1h1v1h1v1h2V5h1V4h1V3h2v2h-1v1h-1v1h-1v2h1v1h1v1h1v2h-2v-1h-1v-1h-1v-1H7v1H6v1H5v1H3v-2h1v-1h1v-1h1V7H5V6H4V5H3V3z" fill="currentColor"/>
    </template>

    <!-- 设置 / Gear -->
    <template v-else-if="name === 'gear'">
      <path d="M6 1h4v2h1l1-1h2v2l-1 1v1h2v4h-2v1l1 1v2h-2l-1-1h-1v2H6v-2H5l-1 1H2v-2l1-1v-1H1V6h2V5L2 4V2h2l1 1h1V1zm1 4v1H6v4h1v1h2v-1h1V6H9V5H7z" fill="currentColor"/>
    </template>

    <!-- 文件夹 / Folder -->
    <template v-else-if="name === 'folder'">
      <path d="M1 3h5v1h1v1h8v8H1V3z" fill="currentColor" opacity="0.18"/>
      <path d="M1 2h5v1h1v1h8v10H1V2zm1 2v2h12V5H6V4H2zm0 3v6h12V7H2z" fill="currentColor"/>
    </template>

    <!-- 打开文件夹 / Folder Open -->
    <template v-else-if="name === 'folder-open'">
      <path d="M1 2h5v1h1v1h6v2H3v6H1V2zm2 5h12l-2 7H1l2-7zm1 1l-1 5h9l1-5H4z" fill="currentColor"/>
    </template>

    <!-- 全部地图 / Globe -->
    <template v-else-if="name === 'globe'">
      <path d="M5 1h6v1h2v1h1v2h1v6h-1v2h-1v1h-2v1H5v-1H3v-1H2v-2H1V5h1V3h1V2h2V1zm1 2v2H4v1H3v4h1v1h2v2h4v-2h2v-1h1V6h-1V5h-2V3H6z" fill="currentColor"/>
      <rect x="7" y="2" width="2" height="12" fill="currentColor" opacity="0.65"/>
      <rect x="2" y="7" width="12" height="2" fill="currentColor" opacity="0.65"/>
    </template>

    <!-- 网格 / Grid -->
    <template v-else-if="name === 'grid' || name === 'grid-on'">
      <path d="M1 1h14v14H1V1zm2 2v3h3V3H3zm5 0v3h5V3H8zM3 8v5h3V8H3zm5 0v5h5V8H8z" fill="currentColor"/>
    </template>

    <!-- 无网格 / Grid Off -->
    <template v-else-if="name === 'grid-off'">
      <path d="M1 1h14v14H1V1zm2 2v10h10V3H3z" fill="currentColor"/>
      <rect x="7" y="7" width="2" height="2" fill="currentColor"/>
    </template>

    <!-- 图片 / Aspect / Image -->
    <template v-else-if="name === 'image' || name === 'aspect'">
      <path d="M1 2h14v12H1V2zm2 2v8h10V4H3z" fill="currentColor"/>
      <rect x="4" y="5" width="2" height="2" fill="currentColor"/>
      <path d="M4 11l3-3 2 2 2-3 2 4H4z" fill="currentColor"/>
    </template>

    <!-- 尺寸 / Ruler -->
    <template v-else-if="name === 'ruler'">
      <path d="M2 4h12v8H2V4zm1 1v6h10V5H3z" fill="currentColor"/>
      <rect x="5" y="5" width="1" height="3" fill="currentColor"/>
      <rect x="8" y="5" width="1" height="4" fill="currentColor"/>
      <rect x="11" y="5" width="1" height="3" fill="currentColor"/>
    </template>

    <!-- 标签 / Tag -->
    <template v-else-if="name === 'tag'">
      <path d="M2 2h6l6 6-6 6-6-6V2zm2 2v3l4 4 3-3-4-4H4z" fill="currentColor"/>
      <rect x="5" y="5" width="2" height="2" fill="currentColor"/>
    </template>

    <!-- 调色板 / Palette -->
    <template v-else-if="name === 'palette'">
      <path d="M5 2h6v1h2v2h1v4h-1v2h-2v1H8v-2h2V8H8V6H6v2H4v2h2v3H4v-1H2V9H1V5h1V3h3V2z" fill="currentColor"/>
      <rect x="5" y="4" width="2" height="2" fill="currentColor"/>
      <rect x="9" y="4" width="2" height="2" fill="currentColor"/>
    </template>

    <!-- 堆叠 / Layers -->
    <template v-else-if="name === 'layers'">
      <path d="M2 2h12v4H2V2zm1 1v2h10V3H3zM2 7h12v3H2V7zm0 4h12v3H2v-3z" fill="currentColor"/>
    </template>

    <!-- 铺满 / Frame -->
    <template v-else-if="name === 'frame'">
      <path d="M1 1h5v2H3v3H1V1zm9 0h5v5h-2V3h-3V1zM1 10h2v3h3v2H1v-5zm12 3v-3h2v5h-5v-2h3z" fill="currentColor"/>
      <rect x="5" y="5" width="6" height="6" fill="currentColor" opacity="0.4"/>
    </template>

    <!-- 复选框 / Checkbox -->
    <template v-else-if="name === 'checkbox'">
      <path d="M2 2h12v12H2V2zm2 2v8h8V4H4z" fill="currentColor"/>
      <path d="M5 8h2v1h1v1h1V8h1V6h2v2h-1v2h-1v1H8v-1H6V9H5V8z" fill="currentColor"/>
    </template>

    <!-- 对勾 / Check -->
    <template v-else-if="name === 'check'">
      <path d="M12 4h2v2h-1v1h-1v1h-1v1h-1v1H9v1H7v-1H6V9H5V8H4V7h2v1h1v1h2V8h1V7h1V6h1V4z" fill="currentColor"/>
    </template>

    <!-- 刷新 / Refresh -->
    <template v-else-if="name === 'refresh'">
      <path d="M5 2h6v1h2v2h1v1h-2V5h-1V4H5v1H4v2H2V5h1V3h2V2zm7 0h2v4h-4V4h2V2zM2 10h2v1h1v1h6v-1h1V9h2v2h-1v2h-2v1H5v-1H3v-2H2v-1zm0 0h4v2H4v2H2v-4z" fill="currentColor"/>
    </template>

    <!-- 星标 / Star -->
    <template v-else-if="name === 'star'">
      <path d="M7 1h2v3h1v1h4v2h-2v1h-1v2h1v4h-2v-1H9v-1H7v1H6v1H4v-4h1V8H4V7H2V5h4V4h1V1z" fill="currentColor"/>
    </template>

    <!-- 空心星标 / Star Outline -->
    <template v-else-if="name === 'star-outline'">
      <path d="M7 1h2v3h5v2h-2v2h1v5h-2v-1H9v-1H7v1H5v1H3V8h1V6H2V4h5V1zm1 2v2H4v1h2v2H5v3h2v-1h2v1h2V8h-1V6h2V5H8V3z" fill="currentColor"/>
    </template>

    <!-- 箱子 / Box -->
    <template v-else-if="name === 'box'">
      <path d="M1 3h14v11H1V3zm2 2v2h10V5H3zm0 3v4h10V8H3zm3 1h4v1H6V9z" fill="currentColor"/>
    </template>

    <!-- 垃圾桶 / Trash -->
    <template v-else-if="name === 'trash'">
      <path d="M5 1h6v1h3v2H2V2h3V1zM3 5h10v9H3V5zm2 2v5h2V7H5zm4 0v5h2V7H9z" fill="currentColor"/>
    </template>

    <!-- 剪贴板 / Clipboard -->
    <template v-else-if="name === 'clipboard'">
      <path d="M5 1h6v1h3v13H2V2h3V1zm1 2v1h4V3H6zm-2 2v8h8V5H4zm1 2h6v1H5V7zm0 2h6v1H5V9zm0 2h4v1H5v-1z" fill="currentColor"/>
    </template>

    <!-- 目标 / Target -->
    <template v-else-if="name === 'target'">
      <path d="M5 1h6v1h2v1h1v2h1v6h-1v2h-1v1h-2v1H5v-1H3v-1H2v-2H1V5h1V3h1V2h2V1zm1 2v1H4v2H3v4h1v2h2v1h4v-1h2v-2h1V6h-1V4h-2V3H6z" fill="currentColor"/>
      <rect x="6" y="6" width="4" height="4" fill="currentColor"/>
    </template>

    <!-- 图钉 / Pin -->
    <template v-else-if="name === 'pin'">
      <path d="M5 2h6v2h-1v3l2 2v1H9v5H7v-5H4V9l2-2V4H5V2z" fill="currentColor"/>
    </template>

    <!-- 保存 / Save -->
    <template v-else-if="name === 'save'">
      <path d="M2 2h10l2 2v10H2V2zm2 2v4h6V4H4zm1 6v2h6v-2H5z" fill="currentColor"/>
    </template>

    <!-- 工具 / Tools -->
    <template v-else-if="name === 'tools'">
      <path d="M2 3h3v1h1v2H5v1H4v2h1v1h2v1H6v2H4v-1H2v-2h1V8H2V5h1V3H2zm7-1h4v2h-1v2h2v3h-2v4h-2V9H8V6h2V4H9V2z" fill="currentColor"/>
    </template>

    <!-- 指南针 / Compass -->
    <template v-else-if="name === 'compass'">
      <path d="M5 1h6v1h2v1h1v2h1v6h-1v2h-1v1h-2v1H5v-1H3v-1H2v-2H1V5h1V3h1V2h2V1zm1 2v1H4v2H3v4h1v2h2v1h4v-1h2v-2h1V6h-1V4h-2V3H6z" fill="currentColor"/>
      <path d="M9 5l-3 2-1 4 4-2 1-4H9z" fill="currentColor"/>
    </template>

    <!-- 加号 / Plus -->
    <template v-else-if="name === 'plus'">
      <path d="M7 2h2v5h5v2H9v5H7V9H2V7h5V2z" fill="currentColor"/>
    </template>

    <!-- 减号 / Minus -->
    <template v-else-if="name === 'minus'">
      <rect x="2" y="7" width="12" height="2" fill="currentColor"/>
    </template>

    <!-- 警告 / Warning -->
    <template v-else-if="name === 'warning'">
      <path d="M7 2h2v2h1v2h1v2h1v2h1v3H3v-3h1V8h1V6h1V4h1V2zm0 4v4h2V6H7zm0 5v2h2v-2H7z" fill="currentColor"/>
    </template>

    <!-- 扫把 / Broom -->
    <template v-else-if="name === 'broom'">
      <path d="M11 1h2v2h-1v2h-1v2h-1v1h2v3h-1v2H9v1H5v-1H3v-2h1V9h3V8h1V6h1V4h1V2h1V1z" fill="currentColor"/>
    </template>

    <!-- 卷轴 / Scroll -->
    <template v-else-if="name === 'scroll'">
      <path d="M3 2h10v2h1v2h-1v6h1v2H3v-2H2v-2h1V4H2V2h1zm2 2v8h6V4H5zm1 2h4v1H6V6zm0 2h4v1H6V8zm0 2h3v1H6v-1z" fill="currentColor"/>
    </template>

    <!-- 鹰徽 / Bird -->
    <template v-else-if="name === 'bird'">
      <path d="M6 2h4v1h1v2h3v2h-2v2h-1v2h1v2H9v-1H7v1H4v-2h1V9H4V7H2V5h3V3h1V2zm1 2v1h2V4H7z" fill="currentColor"/>
    </template>

    <!-- 电话 / Phone -->
    <template v-else-if="name === 'phone'">
      <path d="M4 1h8v14H4V1zm2 2v8h4V3H6zm1 9v1h2v-1H7z" fill="currentColor"/>
    </template>

    <!-- 对话 / Chat -->
    <template v-else-if="name === 'chat'">
      <path d="M2 2h12v9H7l-3 3v-3H2V2zm2 2v5h8V4H4z" fill="currentColor"/>
    </template>

    <!-- 骰子 / Dice -->
    <template v-else-if="name === 'dice'">
      <path d="M2 2h12v12H2V2zm2 2v8h8V4H4z" fill="currentColor" opacity="0.2"/>
      <path d="M2 2h12v12H2V2zm1 1v10h10V3H3z" fill="currentColor"/>
      <rect x="5" y="5" width="2" height="2" fill="currentColor"/>
      <rect x="9" y="5" width="2" height="2" fill="currentColor"/>
      <rect x="7" y="7" width="2" height="2" fill="currentColor"/>
      <rect x="5" y="9" width="2" height="2" fill="currentColor"/>
      <rect x="9" y="9" width="2" height="2" fill="currentColor"/>
    </template>

    <!-- 链接 / Link -->
    <template v-else-if="name === 'link'">
      <path d="M6 3h6v5h-2V6H7V4H6V3zm4 2h3v6H8v-2h3V7h-1V5zM3 5h5v2H5v4h3v2H3V5zm3 4h4v2H6V9z" fill="currentColor"/>
    </template>

    <!-- 闪电 / Zap -->
    <template v-else-if="name === 'zap'">
      <path d="M8 1h3L8 6h4l-6 9 1-6H4l4-8z" fill="currentColor"/>
    </template>

    <!-- 咖啡 / Coffee -->
    <template v-else-if="name === 'coffee'">
      <path d="M4 2h1v2H4V2zm3 0h1v2H7V2zm3 0h1v2h-1V2zM2 6h10v6H9v2H5v-2H2V6zm10 1h2v3h-2V7z" fill="currentColor"/>
    </template>

    <!-- 闪光 / Sparkles -->
    <template v-else-if="name === 'sparkles'">
      <path d="M7 1h2v4h4v2H9v4H7V7H3V5h4V1zm5 9h1v2h2v1h-2v2h-1v-2h-2v-1h2v-2z" fill="currentColor"/>
    </template>

    <!-- 太阳 / Sun & Noon -->
    <template v-else-if="name === 'sun' || name === 'noon'">
      <rect x="7" y="1" width="2" height="2" fill="currentColor"/>
      <rect x="7" y="13" width="2" height="2" fill="currentColor"/>
      <rect x="1" y="7" width="2" height="2" fill="currentColor"/>
      <rect x="13" y="7" width="2" height="2" fill="currentColor"/>
      <rect x="3" y="3" width="2" height="2" fill="currentColor"/>
      <rect x="11" y="3" width="2" height="2" fill="currentColor"/>
      <rect x="3" y="11" width="2" height="2" fill="currentColor"/>
      <rect x="11" y="11" width="2" height="2" fill="currentColor"/>
      <rect x="5" y="5" width="6" height="6" fill="currentColor"/>
    </template>

    <!-- 黎明 / 黄昏 Sunrise / Sunset -->
    <template v-else-if="name === 'sunrise' || name === 'sunset'">
      <rect x="7" y="3" width="2" height="2" fill="currentColor"/>
      <rect x="3" y="5" width="2" height="2" fill="currentColor"/>
      <rect x="11" y="5" width="2" height="2" fill="currentColor"/>
      <path d="M5 7h6v3H5V7z" fill="currentColor"/>
      <rect x="1" y="11" width="14" height="2" fill="currentColor"/>
    </template>

    <!-- 月亮 / Moon -->
    <template v-else-if="name === 'moon'">
      <path d="M6 2h4v1H8v2H7v5h1v2h2v1H6v-1H4v-2H3V6h1V4h2V2z" fill="currentColor"/>
    </template>

    <!-- 云 / Cloud -->
    <template v-else-if="name === 'cloud' || name === 'cloud-sun'">
      <path d="M5 5h5v1h2v2h2v4H2V8h2V6h1V5z" fill="currentColor"/>
    </template>

    <!-- 雨 / Rain -->
    <template v-else-if="name === 'rain'">
      <path d="M4 3h6v1h2v2h2v3H2V6h2V3z" fill="currentColor"/>
      <rect x="4" y="11" width="2" height="3" fill="currentColor"/>
      <rect x="8" y="11" width="2" height="3" fill="currentColor"/>
      <rect x="12" y="11" width="2" height="3" fill="currentColor"/>
    </template>

    <!-- 雪 / Snow -->
    <template v-else-if="name === 'snow'">
      <path d="M7 1h2v14H7V1zM1 7h14v2H1V7zM3 3h2v2H3V3zm8 0h2v2h-2V3zM3 11h2v2H3v-2zm8 0h2v2h-2v-2z" fill="currentColor"/>
    </template>

    <!-- 风 / Wind -->
    <template v-else-if="name === 'wind'">
      <path d="M2 5h9V3h2v4H2V5zm0 4h11v4h-2v-2H2V9z" fill="currentColor"/>
    </template>

    <!-- 卡牌 / Card (临时手牌) -->
    <template v-else-if="name === 'card'">
      <path d="M3 1h8v2h2v12H5v-2H3V1zm1 1v10h6V2H4zm7 2v9H6v1h6V4h-1z" fill="currentColor"/>
      <rect x="6" y="5" width="2" height="3" fill="currentColor"/>
    </template>
  </svg>
</template>

<script setup>
defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 14 }
});
</script>

<style scoped>
.pixel-icon {
  display: inline-block;
  vertical-align: -0.15em;
  flex-shrink: 0;
  image-rendering: pixelated;
}
</style>
