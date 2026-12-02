<template>
  <div 
    class="app-container" 
    :class="[settings?.theme || 'dark-gold', { 'is-box-selecting': isBoxSelecting }]" 
    @mouseup="onWindowMouseUp" 
    @mousemove="onWindowMouseMove"
  >
    <!-- 顶栏标题栏与全局检索 -->
    <header class="title-bar">
      <div class="brand">
        <img class="brand-logo-img" src="./assets/nogubird-icon.png" alt="不咕鸟" />
        <div class="brand-titles">
          <span class="brand-name">不咕鸟地图管理</span>
          <span class="brand-sub">本地战术地图管理工具</span>
        </div>
        <span class="badge-version">v2.5</span>
      </div>

      <!-- 即时模糊与拼音全局检索 (快捷键 / 快速聚焦) -->
      <div class="search-box">
        <PixelIcon class="search-icon" name="search" :size="14" />
        <input 
          ref="searchInput"
          v-model="searchKeyword" 
          placeholder="即时搜索：名称、拼音 (如 jg=酒馆, dl=地牢)、规格... [快捷键: /]" 
          @input="onSearchInput"
        />
        <span v-if="searchKeyword" class="clear-btn" @click="clearSearch" title="清空搜索">✕</span>
        <kbd class="kbd-hint" v-else>/</kbd>
      </div>

      <div class="top-actions">
        <!-- 临时手牌抽屉开关 -->
        <button 
          class="btn-stash-toggle" 
          :class="{ active: showStashDrawer || stashIds.length > 0 }"
          @click="showStashDrawer = !showStashDrawer"
          title="展开/折叠临时手牌栏 (快捷键: T)"
        >
          <PixelIcon class="btn-icon" name="card" :size="14" />
          <span class="stash-label">临时手牌</span>
          <span class="stash-count-badge">{{ stashIds.length }}</span>
        </button>

        <!-- 指南与关于开关（归纳 Atlas VTT 指南、作者信息与免责声明） -->
        <button 
          class="btn-settings-toggle" 
          @click="showGuideModal = true"
          title="Atlas VTT 联动指南、作者信息与免责声明"
        >
          <PixelIcon class="btn-icon" name="scroll" :size="14" />
          <span>指南与关于</span>
        </button>

        <!-- 工具设置开关 -->
        <button 
          class="btn-settings-toggle" 
          @click="showSettingsModal = true"
          title="系统设置与偏好"
        >
          <PixelIcon class="btn-icon" name="gear" :size="14" />
          <span>设置</span>
        </button>

        <button class="btn-primary-action" @click="openAddSourceModal">
          <PixelIcon class="btn-icon" name="folder" :size="14" /> 导入地图源
        </button>
      </div>
    </header>

    <!-- 主体视窗区域 -->
    <div class="main-body">
      <!-- 左侧边栏：分面漏斗与多维过滤 -->
      <aside class="sidebar">
        <!-- 核心视图快捷导航 -->
        <div class="sidebar-section">
          <div class="quick-views">
            <div 
              class="quick-view-item" 
              :class="{ active: currentSpecialView === 'ALL' && selectedSourceId === null }"
              @click="setSpecialView('ALL')"
            >
              <span><PixelIcon name="globe" :size="13" /> 全部地图</span>
              <span class="count-badge">{{ totalMapsCount }}</span>
            </div>
            <div 
              class="quick-view-item favorite-item" 
              :class="{ 
                active: currentSpecialView === 'FAVORITES',
                'drop-target-ready': draggingMapIds.length > 0,
                'drop-target-hover': dragOverTarget.type === 'favorite'
              }"
              @click="setSpecialView('FAVORITES')"
              @dragover.prevent="onDragOverTarget('favorite', 'FAVORITES', $event)"
              @dragleave="onDragLeaveTarget('favorite', 'FAVORITES')"
              @drop.prevent="onDropToFavorite($event)"
            >
              <span><PixelIcon name="star" :size="13" /> 我的收藏</span>
              <span class="count-badge gold">{{ favoriteIds.length }}</span>
            </div>
            <div 
              class="quick-view-item stash-item" 
              :class="{ 
                active: currentSpecialView === 'STASH',
                'drop-target-ready': draggingMapIds.length > 0,
                'drop-target-hover': dragOverTarget.type === 'stash'
              }"
              @click="setSpecialView('STASH')"
              @dragover.prevent="onDragOverTarget('stash', 'STASH', $event)"
              @dragleave="onDragLeaveTarget('stash', 'STASH')"
              @drop.prevent="onDropToStash($event)"
            >
              <span><PixelIcon name="card" :size="13" /> 临时手牌</span>
              <span class="count-badge accent">{{ stashIds.length }}</span>
            </div>
          </div>
        </div>

        <!-- 源文件夹管理 -->
        <div class="sidebar-section">
          <div class="section-title">
            <span><PixelIcon name="folder" :size="13" /> 源目录 ({{ sources.length }})</span>
            <button class="btn-text-action" @click="openAddSourceModal">+ 导入</button>
          </div>
          <div class="source-list">
            <div 
              v-for="src in sources" 
              :key="src.id" 
              class="source-item"
              :class="{ 
                active: selectedSourceId === src.id && currentSpecialView === 'ALL',
                'drop-target-ready': draggingMapIds.length > 0,
                'drop-target-hover': dragOverTarget.type === 'source' && dragOverTarget.id === src.id
              }"
              @click="selectSource(src.id)"
              @dragover.prevent="onDragOverTarget('source', src.id, $event)"
              @dragleave="onDragLeaveTarget('source', src.id)"
              @drop.prevent="onDropToSource(src, $event)"
            >
              <div class="src-info" :title="src.path">
                <PixelIcon class="src-icon" name="folder-open" :size="13" />
                <span class="src-name">{{ src.name }}</span>
              </div>
              <span class="remove-src" @click.stop="removeSource(src.id)" title="从索引中移除此源">✕</span>
            </div>
          </div>
        </div>

        <!-- 网格规格 -->
        <div class="sidebar-section">
          <div class="section-title">
            <span><PixelIcon name="grid" :size="13" /> 网格规格</span>
          </div>
          <div class="filter-pills">
            <button 
              class="pill-btn" 
              :class="{ active: gridFilter === 'ALL' }" 
              @click="gridFilter = 'ALL'"
            >全部</button>
            <button 
              class="pill-btn" 
              :class="{ active: gridFilter === 'GRID' }" 
              @click="gridFilter = 'GRID'"
            ><PixelIcon name="grid-on" :size="12" /> GRID</button>
            <button 
              class="pill-btn" 
              :class="{ active: gridFilter === 'N_GRID' }" 
              @click="gridFilter = 'N_GRID'"
            ><PixelIcon name="grid-off" :size="12" /> N-GRID</button>
          </div>
        </div>

        <!-- 地形长宽比形状分面 -->
        <div class="sidebar-section">
          <div class="section-title">
            <span><PixelIcon name="aspect" :size="13" /> 长宽比形状</span>
          </div>
          <div class="filter-pills filter-pills-wrap">
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: shapeFilter === 'ALL' }" 
              @click="shapeFilter = 'ALL'"
            >全部</button>
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: shapeFilter === 'SQUARE' }" 
              @click="shapeFilter = 'SQUARE'"
              title="长宽相近的正方形"
            >正方 1:1</button>
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: shapeFilter === 'LANDSCAPE' }" 
              @click="shapeFilter = 'LANDSCAPE'"
              title="宽幅横版"
            >宽幅横版</button>
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: shapeFilter === 'PORTRAIT' }" 
              @click="shapeFilter = 'PORTRAIT'"
              title="竖向长幅"
            >竖向长幅</button>
          </div>
        </div>

        <!-- 尺寸规模分面 -->
        <div class="sidebar-section">
          <div class="section-title">
            <span><PixelIcon name="ruler" :size="13" /> 尺寸规模</span>
          </div>
          <div class="filter-pills filter-pills-wrap">
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: sizeScaleFilter === 'ALL' }" 
              @click="sizeScaleFilter = 'ALL'"
            >全部</button>
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: sizeScaleFilter === 'SMALL' }" 
              @click="sizeScaleFilter = 'SMALL'"
              title="小于 20x20 规格"
            >小型 (&lt;20)</button>
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: sizeScaleFilter === 'MEDIUM' }" 
              @click="sizeScaleFilter = 'MEDIUM'"
              title="20x20 到 35x35 规格"
            >标准 (20-35)</button>
            <button 
              class="pill-btn pill-sm" 
              :class="{ active: sizeScaleFilter === 'LARGE' }" 
              @click="sizeScaleFilter = 'LARGE'"
              title="大于 35x35 规格"
            >宏大 (&gt;35)</button>
          </div>
        </div>

        <!-- 多标签复合筛选（AND / OR 逻辑） -->
        <div class="sidebar-section tags-section">
          <div class="section-title">
            <div class="title-with-logic">
              <span><PixelIcon name="tag" :size="13" /> 地图标签</span>
              <div class="logic-switch" title="复合过滤逻辑切换">
                <span 
                  class="logic-btn" 
                  :class="{ active: tagLogic === 'AND' }"
                  @click="tagLogic = 'AND'"
                >AND</span>
                <span 
                  class="logic-btn" 
                  :class="{ active: tagLogic === 'OR' }"
                  @click="tagLogic = 'OR'"
                >OR</span>
              </div>
            </div>
            <button class="btn-text-action" @click="openCreateTagModal">+ 新建</button>
          </div>

          <div class="tag-meta-tip">
            <span>按住 <kbd>Ctrl</kbd> 可多选标签</span>
            <button v-if="selectedTags.length > 0" class="btn-clear-tags" @click="selectedTags = []">清空</button>
          </div>

          <div class="tag-capsules">
            <div 
              v-for="tag in tags" 
              :key="tag.id" 
              class="tag-capsule"
              :class="{ 
                selected: selectedTags.includes(tag.name),
                'drop-target-ready': draggingMapIds.length > 0,
                'drop-target-hover': dragOverTarget.type === 'tag' && dragOverTarget.id === tag.name
              }"
              :style="{ 
                borderColor: tag.color, 
                color: selectedTags.includes(tag.name) ? '#141414' : tag.color,
                backgroundColor: selectedTags.includes(tag.name) ? tag.color : 'transparent'
              }"
              @click="onTagClick(tag.name, $event)"
              @dragover.prevent="onDragOverTarget('tag', tag.name, $event)"
              @dragleave="onDragLeaveTarget('tag', tag.name)"
              @drop.prevent="onDropToTag(tag.name, $event)"
            >
              <span class="tag-hash">#</span>
              <span class="tag-text">{{ tag.name }}</span>
              <span class="tag-count" v-if="tagCounts[tag.name]">{{ tagCounts[tag.name] }}</span>
              <span class="tag-palette-icon" @click.stop="openEditTagModal(tag)" title="编辑标签颜色"><PixelIcon name="palette" :size="12" /></span>
            </div>
          </div>
        </div>
      </aside>

      <!-- 中间主视窗：瀑布流与地图列表 -->
      <main class="content-area" ref="contentArea" @mousedown="onContentMouseDown">
        <!-- 顶层工具栏 -->
        <div class="toolbar">
          <div class="toolbar-left">
            <div class="status-summary">
              显示 <strong>{{ displayedGroupItems.length }}</strong> 项
              <span v-if="isGroupingVariants">
                (聚合成 {{ displayedGroupItems.length }} 组 / 共 {{ rawFilteredMaps.length }} 张)
              </span>
              <span v-else>
                / 共 {{ totalMapsCount }} 张
              </span>
              <span v-if="currentSpecialView === 'FAVORITES'" class="view-tag-badge gold"><PixelIcon name="star" :size="12" /> 我的收藏</span>
              <span v-if="currentSpecialView === 'STASH'" class="view-tag-badge accent"><PixelIcon name="card" :size="12" /> 临时手牌</span>
            </div>
          </div>

          <div class="toolbar-right">
            <!-- 变体堆叠折叠开关 (大幅降低列表冗余) -->
            <button 
              class="btn-tool" 
              :class="{ active: isGroupingVariants }"
              @click="isGroupingVariants = !isGroupingVariants"
              title="合并同源昼夜、天气等变体版本"
            >
              <span><PixelIcon name="layers" :size="13" /> 变体堆叠</span>
              <span class="toggle-dot" :class="{ on: isGroupingVariants }"></span>
            </button>

            <!-- 缩略图全貌 / 铺满模式切换 -->
            <div class="fit-mode-toggle" title="切换缩略图预览模式">
              <button 
                class="btn-fit-toggle" 
                :class="{ active: imageFitMode === 'contain' }"
                @click="imageFitMode = 'contain'"
                title="全貌模式：完整显示地图画面，保留黑边"
              >
                <PixelIcon name="image" :size="12" /> 全貌
              </button>
              <button 
                class="btn-fit-toggle" 
                :class="{ active: imageFitMode === 'cover' }"
                @click="imageFitMode = 'cover'"
                title="铺满模式：自适应裁切填充卡片"
              >
                <PixelIcon name="frame" :size="12" /> 铺满
              </button>
            </div>

            <!-- 排序下拉 -->
            <div class="sort-selector-wrap">
              <span class="sort-label">排序:</span>
              <select v-model="sortBy" class="sort-select">
                <option value="default">默认顺序</option>
                <option value="name-asc">名称 A → Z</option>
                <option value="name-desc">名称 Z → A</option>
                <option value="size-desc">体积 (大→小)</option>
                <option value="size-asc">体积 (小→大)</option>
                <option value="mtime-desc">最新修改</option>
              </select>
            </div>

            <!-- 缩略图尺寸滑块 -->
            <div class="size-slider-wrap" title="调节卡片自适应尺寸">
              <span class="slider-label">卡片:</span>
              <input 
                type="range" 
                min="180" 
                max="380" 
                step="10" 
                v-model.number="cardMinSize" 
              />
              <span class="slider-value">{{ cardMinSize }}px</span>
            </div>

            <!-- 批量选择模式开关 -->
            <button 
              class="btn-tool" 
              :class="{ active: isBatchMode || selectedMapIds.size > 0 }"
              @click="toggleBatchMode"
              title="切换批量框选模式"
            >
              <PixelIcon name="checkbox" :size="12" /> 批量 ({{ selectedMapIds.size }})
            </button>

            <!-- 重新扫描更新 -->
            <button class="btn-tool" @click="scanMaps" :disabled="isScanning" title="检测新加入的地图文件">
              <PixelIcon name="refresh" :size="13" :class="{ 'spin-icon': isScanning }" /> 
              {{ isScanning ? '扫描中' : '同步' }}
            </button>
          </div>
        </div>

        <!-- 瀑布流自适应卡片容器（绝对健康行高，彻底告别压扁） -->
        <div 
          class="grid-viewport" 
          ref="viewport"
          :style="{ 
            '--card-min-size': cardMinSize + 'px',
            '--thumb-height': Math.round(cardMinSize * 0.72) + 'px'
          }"
          @scroll="onViewportScroll"
        >
          <div 
            v-for="item in visibleItems" 
            :key="item.id" 
            class="map-card"
            :class="{ 
              active: activeMap?.id === item.primaryMap.id || activeMap?.id === (item.activeVariant || item.primaryMap).id,
              selected: selectedMapIds.has(item.primaryMap.id),
              'is-stack': item.variants.length > 1,
              'is-dragging': draggingMapIds.includes((item.activeVariant || item.primaryMap).id) || draggingMapIds.includes(item.primaryMap.id)
            }"
            :data-id="item.primaryMap.id"
            draggable="true"
            @dragstart="onCardDragStart(item.activeVariant || item.primaryMap, $event)"
            @dragend="onCardDragEnd"
            @contextmenu.prevent="openCardContextMenu(item, $event)"
            @click="onCardClick(item.activeVariant || item.primaryMap, $event)"
            @dblclick="openCanvasRoam(item.activeVariant || item.primaryMap)"
          >
            <!-- 勾选框徽标 -->
            <div 
              class="selection-checkbox" 
              :class="{ checked: selectedMapIds.has(item.primaryMap.id) }"
              @click.stop="toggleMapSelection(item.primaryMap.id)"
              title="勾选/取消勾选"
            >
              <span v-if="selectedMapIds.has(item.primaryMap.id)">✓</span>
            </div>

            <!-- 快捷加入临时手牌按钮 -->
            <button 
              class="quick-stash-btn" 
              :class="{ in: stashIds.includes(item.primaryMap.id) }"
              @click.stop="toggleStash(item.primaryMap.id)"
              title="加入/移出临时手牌 (快捷键: T)"
            >
              <PixelIcon name="card" :size="12" />
            </button>

            <!-- 快捷星标收藏按钮 -->
            <button 
              class="quick-star-btn" 
              :class="{ active: favoriteIds.includes(item.primaryMap.id) }"
              @click.stop="toggleFavorite(item.primaryMap.id)"
              title="收藏此地图 (快捷键: F)"
            >
              ★
            </button>

            <!-- 缩略图区域 -->
            <div class="card-thumb">
              <img 
                :src="'/thumbnail?id=' + (item.activeVariant || item.primaryMap).id + '&path=' + encodeURIComponent((item.activeVariant || item.primaryMap).fullPath)" 
                :class="imageFitMode"
                draggable="false"
                loading="lazy" 
                @error="onThumbError($event, (item.activeVariant || item.primaryMap).fullPath)"
              />

              <!-- 变体堆叠徽章 -->
              <div 
                v-if="item.variants.length > 1" 
                class="variant-badge" 
                title="该场景包含多张变体地图"
              >
                +{{ item.variants.length }} 变体
              </div>

              <!-- 网格与尺寸浮动徽章 -->
              <div class="badges-overlay">
                <span class="grid-badge" :class="(item.activeVariant || item.primaryMap).isGrid ? 'grid' : 'ngrid'">
                  {{ (item.activeVariant || item.primaryMap).isGrid ? 'GRID' : 'N-GRID' }}
                </span>
                <span v-if="(item.activeVariant || item.primaryMap).dimensions" class="dim-badge">
                  {{ (item.activeVariant || item.primaryMap).dimensions }}
                </span>
              </div>
            </div>

            <!-- 变体快速划移点选切换条 (不用点进大图即可随手看夜间/雪天) -->
            <div v-if="item.variants.length > 1" class="variant-scrubber" @click.stop>
              <span 
                v-for="v in item.variants" 
                :key="v.id"
                class="scrub-dot"
                :class="{ active: (item.activeVariant?.id || item.primaryMap.id) === v.id }"
                @mouseenter="item.activeVariant = v"
                :title="v.alias || v.diskName"
              ></span>
            </div>

            <!-- 卡片文本与轻量信息 -->
            <div class="card-info">
              <div class="card-title" :title="(item.activeVariant || item.primaryMap).alias || (item.activeVariant || item.primaryMap).diskName">
                {{ (item.activeVariant || item.primaryMap).alias || (item.activeVariant || item.primaryMap).diskName }}
              </div>
              <div class="card-meta">
                <span class="card-category" :title="(item.activeVariant || item.primaryMap).category">
                  {{ (item.activeVariant || item.primaryMap).category }}
                </span>
                <span class="card-size-text">{{ formatFileSize((item.activeVariant || item.primaryMap).size) }}</span>
              </div>
              <div class="card-tags" v-if="(item.activeVariant || item.primaryMap).tags?.length">
                <span 
                  v-for="t in (item.activeVariant || item.primaryMap).tags" 
                  :key="t" 
                  class="mini-tag"
                  :style="{ color: getTagColor(t), borderColor: getTagColor(t) }"
                  @click.stop="addTagToFilter(t)"
                  title="点击将此标签加入筛选"
                >#{{ t }}</span>
              </div>
            </div>
          </div>

          <!-- 空状态引导 -->
          <div v-if="displayedGroupItems.length === 0" class="empty-grid-guide">
            <template v-if="sources.length === 0">
              <div class="empty-icon">🗺️</div>
              <div class="empty-title">欢迎使用不咕鸟地图管理</div>
              <div class="empty-desc">尚未添加本地地图文件夹，导入目录后即可离线浏览、打标与检索。</div>
              <button class="btn-primary-action" @click="openAddSourceModal">+ 导入地图源文件夹</button>
            </template>
            <template v-else>
              <div class="empty-icon">🔍</div>
              <div class="empty-title">暂无匹配的地图</div>
              <div class="empty-desc">尝试清空搜索关键词或调整左侧筛选条件。</div>
            </template>
          </div>

          <!-- 加载更多指示器 -->
          <div v-if="hasMoreItems" class="load-more-hint">
            <span>向下滚动自动载入更多 (已显示 {{ visibleItems.length }} / {{ displayedGroupItems.length }})...</span>
          </div>
        </div>

        <!-- 卡片右键快捷菜单 -->
        <div 
          v-if="contextMenu.visible" 
          class="card-context-menu"
          :style="{ left: contextMenu.x + 'px', top: contextMenu.y + 'px' }"
          @click.stop
        >
          <div class="ctx-header" v-if="contextMenu.batchCount > 1">
            已选中 {{ contextMenu.batchCount }} 张地图
          </div>
          <div class="ctx-item" v-if="contextMenu.batchCount <= 1" @click="runContextAction('roam')">
            🔍 缩放漫游大图
          </div>
          <div class="ctx-item" v-if="contextMenu.batchCount <= 1" @click="runContextAction('favorite')">
            {{ favoriteIds.includes(contextMenu.map?.id) ? '☆ 取消收藏' : '★ 加入收藏' }}
          </div>
          <div class="ctx-item" @click="runContextAction('stash')">
            {{ contextMenu.batchCount > 1 ? '🃏 批量加入临时手牌' : (stashIds.includes(contextMenu.map?.id) ? '🃏 移出临时手牌' : '🃏 加入临时手牌') }}
          </div>
          <div class="ctx-item" v-if="contextMenu.batchCount <= 1" @click="runContextAction('wiki')">
            📋 复制 Atlas VTT 维基链接
          </div>
          <div class="ctx-item" v-if="contextMenu.batchCount <= 1" @click="runContextAction('explorer')">
            📂 打开所在文件夹
          </div>
          <div class="ctx-divider"></div>
          <div class="ctx-item" @click="runContextAction('move')">
            📦 {{ contextMenu.batchCount > 1 ? `移动选中的 ${contextMenu.batchCount} 张地图...` : '移动到文件夹...' }}
          </div>
          <div class="ctx-item danger" @click="runContextAction('delete')">
            🗑️ {{ contextMenu.batchCount > 1 ? `删除选中的 ${contextMenu.batchCount} 张地图...` : '删除此地图...' }}
          </div>
        </div>

        <!-- 框选矩形遮罩层 (Rubber-band Selection Box) -->
        <div 
          v-if="isBoxSelecting" 
          class="selection-box"
          :style="{
            left: selectionBoxRect.left + 'px',
            top: selectionBoxRect.top + 'px',
            width: selectionBoxRect.width + 'px',
            height: selectionBoxRect.height + 'px'
          }"
        ></div>

        <!-- 底部批量操作栏 (选中项目时滑出) -->
        <transition name="slide-up">
          <div v-if="selectedMapIds.size > 0" class="batch-bar">
            <div class="batch-bar-content">
              <div class="batch-count">
                已选中 <strong>{{ selectedMapIds.size }}</strong> 张地图
                <span class="batch-drag-tip">（可直接拖动选中卡片到左侧标签或目录）</span>
              </div>
              <div class="batch-actions">
                <button class="btn-batch" @click="selectAllCurrent">全选当前</button>
                <button class="btn-batch" @click="clearSelection">取消选择</button>
                <div class="batch-divider"></div>
                <button class="btn-batch btn-accent" @click="batchAddToStash"><PixelIcon name="card" :size="12" /> 加入临时手牌</button>
                <button class="btn-batch btn-accent" @click="openBatchTagModal"><PixelIcon name="tag" :size="12" /> 批量打标</button>
                <button class="btn-batch btn-gold" @click="openBatchMoveModal"><PixelIcon name="box" :size="12" /> 移动到文件夹...</button>
                <button v-if="currentSpecialView === 'FAVORITES'" class="btn-batch" @click="batchRemoveFavorites">☆ 移出收藏</button>
                <button class="btn-batch btn-danger" @click="openBatchDeleteModal"><PixelIcon name="trash" :size="12" /> 删除...</button>
              </div>
            </div>
          </div>
        </transition>

        <!-- 底部收纳式临时手牌抽屉 -->
        <transition name="stash-slide">
          <div v-if="showStashDrawer" class="stash-drawer">
            <div class="stash-header">
              <div class="stash-title">
                <PixelIcon class="icon" name="card" :size="14" />
                <strong>临时手牌 ({{ stashMaps.length }})</strong>
                <span class="stash-sub">临时保存的常用地图，快速调用</span>
              </div>
              <div class="stash-tools">
                <button class="btn-stash-tool" @click="copyAllStashWikis" title="复制全部手牌的 Atlas VTT 维基链接">
                  <PixelIcon name="clipboard" :size="12" /> 复制全部维基链接
                </button>
                <button class="btn-stash-tool btn-danger-text" @click="clearStash" title="清空临时手牌">
                  <PixelIcon name="trash" :size="12" /> 清空手牌
                </button>
                <button class="btn-close-stash" @click="showStashDrawer = false">✕ 收起</button>
              </div>
            </div>

            <div class="stash-body">
              <div v-if="stashMaps.length === 0" class="stash-empty">
                暂无手牌。点击卡片左上角 <PixelIcon name="card" :size="12" /> 或按 <kbd>T</kbd> 键将地图加入临时手牌。
              </div>
              <div 
                v-for="map in stashMaps" 
                :key="map.id" 
                class="stash-card"
                @click="openCanvasRoam(map)"
              >
                <img :src="'/thumbnail?id=' + map.id + '&path=' + encodeURIComponent(map.fullPath)" />
                <div class="stash-card-info">
                  <span class="stash-card-title">{{ map.alias || map.diskName }}</span>
                  <span class="stash-card-dim">{{ map.dimensions || (map.isGrid ? 'GRID' : 'N-GRID') }}</span>
                </div>
                <button class="stash-card-del" @click.stop="toggleStash(map.id)" title="从手牌中移出">✕</button>
              </div>
            </div>
          </div>
        </transition>
      </main>

      <!-- 右侧抽屉：地图属性与标签操作 -->
      <aside v-if="activeMap" class="inspector">
        <div class="inspector-header">
          <div class="inspector-title-wrap">
            <PixelIcon class="inspector-badge-icon" name="target" :size="15" />
            <div class="inspector-title-text">
              <h3>地图属性与操作</h3>
              <span class="inspector-sub">属性编辑与协同操作</span>
            </div>
          </div>
          <button class="btn-close" @click="activeMap = null" title="关闭面板 (Esc)">✕</button>
        </div>

        <div class="inspector-body">
          <!-- 快捷操作栏 -->
          <div class="inspector-quick-row">
            <button 
              class="btn-inspector-action" 
              :class="{ active: favoriteIds.includes(activeMap.id) }"
              @click="toggleFavorite(activeMap.id)"
            >
              {{ favoriteIds.includes(activeMap.id) ? '★ 已加入收藏' : '☆ 收藏地图' }}
            </button>
            <button 
              class="btn-inspector-action" 
              :class="{ active: stashIds.includes(activeMap.id) }"
              @click="toggleStash(activeMap.id)"
            >
              <PixelIcon name="card" :size="13" /> {{ stashIds.includes(activeMap.id) ? '已在手牌中' : '加入临时手牌' }}
            </button>
          </div>

          <!-- 1. 基础标识与虚拟命名 -->
          <div class="inspector-section">
            <div class="section-title">
              <span><PixelIcon name="pin" :size="12" /> 标识与别名</span>
            </div>
            <div class="form-group compact">
              <label>显示别名 (仅本地索引，不修改原文件)</label>
              <div class="input-with-mini-btn">
                <input 
                  v-model="activeMap.alias" 
                  @blur="saveAlias"
                  @keyup.enter="saveAlias"
                  placeholder="自定义该地图显示别名..." 
                />
                <button class="btn-mini-save" @click="saveAlias" title="保存别名"><PixelIcon name="save" :size="12" /> 保存</button>
              </div>
            </div>
            <div class="form-group compact">
              <label>物理文件与规格尺寸</label>
              <div class="path-info-box">
                <div class="path-filename" :title="activeMap.diskName">{{ activeMap.diskName }}</div>
                <div class="path-specs">
                  <span class="spec-pill" v-if="activeMap.dimensions"><PixelIcon name="ruler" :size="12" /> 规格尺寸: {{ activeMap.dimensions }}</span>
                  <span class="spec-pill"><PixelIcon name="save" :size="12" /> {{ formatFileSize(activeMap.size) }}</span>
                  <span class="spec-pill"><PixelIcon name="folder" :size="12" /> {{ activeMap.category }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 2. 结构化标签体系 (网格、时段、天气) -->
          <div class="inspector-section">
            <div class="section-title">
              <span><PixelIcon name="tag" :size="12" /> 环境与属性标签</span>
            </div>

            <!-- ① 网格规范 (GRID / N-GRID) -->
            <div class="tag-group-box">
              <div class="tag-group-header">
                <span class="tag-group-title">网格规范:</span>
                <span class="tag-mode-indicator" :class="{ multi: settings.multiGridTag }">
                  {{ settings.multiGridTag ? '可复选' : '互斥单选' }}
                </span>
              </div>
              <div class="segmented-tag-row grid-row">
                <button 
                  v-for="g in GRID_TAGS" 
                  :key="g.name"
                  class="btn-segment-tag grid-tag"
                  :class="{ active: hasStructuredTag(g.name) }"
                  @click="toggleStructuredTag('grid', g.name)"
                  :title="settings.multiGridTag ? '点击切换' : '单选：点击自动替换'"
                >
                  <PixelIcon class="tag-icon" :name="g.icon" :size="12" />
                  <span>{{ g.name }}</span>
                  <span class="active-check" v-if="hasStructuredTag(g.name)">✓</span>
                </button>
              </div>
            </div>

            <!-- ② 环境时段 (白天、黑夜、黄昏、正午、黎明) -->
            <div class="tag-group-box">
              <div class="tag-group-header">
                <span class="tag-group-title">环境时段:</span>
                <span class="tag-mode-indicator" :class="{ multi: settings.multiTimeTag }">
                  {{ settings.multiTimeTag ? '可复选' : '互斥单选' }}
                </span>
              </div>
              <div class="segmented-tag-row time-row">
                <button 
                  v-for="t in TIME_TAGS" 
                  :key="t.name"
                  class="btn-segment-tag time-tag"
                  :class="{ active: hasStructuredTag(t.name) }"
                  @click="toggleStructuredTag('time', t.name)"
                  :title="t.name + (settings.multiTimeTag ? ' (可复选)' : ' (单选)')"
                >
                  <PixelIcon class="tag-icon" :name="t.icon" :size="12" />
                  <span>{{ t.name }}</span>
                  <span class="active-check" v-if="hasStructuredTag(t.name)">✓</span>
                </button>
              </div>
            </div>

            <!-- ③ 天气气候 (风、雪、雨、云、阴、晴) -->
            <div class="tag-group-box">
              <div class="tag-group-header">
                <span class="tag-group-title">天气气候:</span>
                <span class="tag-mode-indicator" :class="{ multi: settings.multiWeatherTag }">
                  {{ settings.multiWeatherTag ? '可复选' : '互斥单选' }}
                </span>
              </div>
              <div class="segmented-tag-row weather-row">
                <button 
                  v-for="w in WEATHER_TAGS" 
                  :key="w.name"
                  class="btn-segment-tag weather-tag"
                  :class="{ active: hasStructuredTag(w.name) }"
                  @click="toggleStructuredTag('weather', w.name)"
                  :title="w.name + (settings.multiWeatherTag ? ' (可复选)' : ' (单选)')"
                >
                  <PixelIcon class="tag-icon" :name="w.icon" :size="12" />
                  <span>{{ w.name }}</span>
                  <span class="active-check" v-if="hasStructuredTag(w.name)">✓</span>
                </button>
              </div>
            </div>

            <!-- ④ 主题与自定义标签 -->
            <div class="tag-group-box theme-tags-box">
              <div class="tag-group-header">
                <span class="tag-group-title">分类与主题标签:</span>
                <span class="tag-count-hint">({{ generalTagsForActiveMap.length }})</span>
              </div>

              <div class="map-tag-editor">
                <span 
                  v-for="t in generalTagsForActiveMap" 
                  :key="t" 
                  class="tag-pill"
                  :style="{ color: getTagColor(t), borderColor: getTagColor(t) }"
                >
                  #{{ t }}
                  <span class="del-tag" @click="removeTagFromMap(t)" title="移除此标签">✕</span>
                </span>
                <span v-if="!generalTagsForActiveMap.length" class="no-tags-tip">无通用主题标签</span>
              </div>

              <!-- 自定义快速输入打标框 (回车即时保存并自动录入全局标签库) -->
              <div class="tag-input-row">
                <input 
                  v-model="customTagInput" 
                  placeholder="输入任意自定义标签 (如地牢/酒馆/Boss战)..." 
                  @keyup.enter="submitCustomTag"
                />
                <button class="btn-tag-add" @click="submitCustomTag" :disabled="!customTagInput.trim()">
                  + 添加
                </button>
              </div>

              <!-- 候选已有标签快速点选 -->
              <div class="available-tags-shelf" v-if="availableTagsForActiveMap.length > 0">
                <span class="shelf-label">已有词库快速点选:</span>
                <div class="shelf-chips">
                  <span 
                    v-for="t in availableTagsForActiveMap" 
                    :key="t.id"
                    class="shelf-chip"
                    :style="{ color: t.color, borderColor: t.color }"
                    @click="addTagToMapDirect(t.name)"
                    title="点击将此标签添加到当前地图"
                  >
                    + #{{ t.name }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 3. VTT 协同与系统操作 -->
          <div class="inspector-section actions-section">
            <div class="section-title">
              <span><PixelIcon name="tools" :size="12" /> 协同与系统操作</span>
            </div>
            <div class="action-buttons">
              <button class="btn-primary" @click="openCanvasRoam(activeMap)">
                <PixelIcon name="search" :size="13" /> 缩放漫游大图 (Space / 双击)
              </button>
              <button class="btn-secondary" @click="copyAtlasWiki(activeMap)">
                <PixelIcon name="clipboard" :size="13" /> 复制 Atlas VTT 维基链接
              </button>
              <button class="btn-secondary" @click="openInExplorer(activeMap)">
                <PixelIcon name="folder-open" :size="13" /> 在文件夹中定位
              </button>
              <button class="btn-secondary" @click="singlePhysicalMove(activeMap)">
                <PixelIcon name="box" :size="13" /> 移动此地图到其他目录...
              </button>
              <button class="btn-secondary btn-danger-tone" @click="singleDeleteMap(activeMap)">
                <PixelIcon name="trash" :size="13" /> 删除此地图...
              </button>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <!-- 内置缩放漫游画布 (Canvas / PanZoom) -->
    <div 
      v-if="roamMap" 
      class="canvas-roam-modal"
      @wheel.prevent="onRoamWheel"
      @mousedown="onRoamMouseDown"
      @mousemove="onRoamMouseMove"
      @mouseup="onRoamMouseUp"
    >
      <!-- 顶栏快捷状态栏 -->
      <div class="roam-top-bar">
        <div class="roam-meta">
          <PixelIcon class="roam-icon" name="compass" :size="16" />
          <span class="roam-title">{{ roamMap.alias || roamMap.diskName }}</span>
          <span class="roam-res" v-if="roamImageNatural.width">
            {{ roamImageNatural.width }} × {{ roamImageNatural.height }} px
          </span>
          <span v-if="roamMap.dimensions" class="roam-dim">规格: {{ roamMap.dimensions }}</span>
          
          <!-- 漫游模式下的变体快捷切换 -->
          <div v-if="currentRoamGroupVariants.length > 1" class="roam-variant-switcher">
            <span class="switcher-label">变体:</span>
            <button 
              v-for="v in currentRoamGroupVariants" 
              :key="v.id"
              class="btn-roam-variant"
              :class="{ active: roamMap.id === v.id }"
              @click.stop="switchRoamVariant(v)"
            >
              {{ getVariantShortName(v) }}
            </button>
          </div>
        </div>

        <div class="roam-controls">
          <span class="roam-zoom-badge">{{ Math.round(roamScale * 100) }}%</span>
          <button class="btn-roam-tool" @click="zoomIn" title="放大 (+)"><PixelIcon name="plus" :size="13" /></button>
          <button class="btn-roam-tool" @click="zoomOut" title="缩小 (-)"><PixelIcon name="minus" :size="13" /></button>
          <button class="btn-roam-tool" @click="resetRoamFit" title="自适应窗口 (0)"><PixelIcon name="frame" :size="12" /> 自适应</button>
          <button class="btn-roam-tool" @click="resetRoam100" title="100% 原始像素 (1)"><PixelIcon name="search" :size="12" /> 1:1 像素</button>
          <button class="btn-roam-tool" @click="toggleFavorite(roamMap.id)" :title="favoriteIds.includes(roamMap.id) ? '已收藏' : '收藏'">
            {{ favoriteIds.includes(roamMap.id) ? '★ 已收藏' : '☆ 收藏' }}
          </button>
          <button class="btn-roam-tool" @click="toggleStash(roamMap.id)">
            <PixelIcon name="card" :size="13" /> {{ stashIds.includes(roamMap.id) ? '移出手牌' : '加入手牌' }}
          </button>
          <button class="btn-roam-tool btn-close-roam" @click="closeCanvasRoam" title="退出漫游 (Esc)">✕ 退出 (Esc)</button>
        </div>
      </div>

      <!-- 漫游视窗舞台 -->
      <div class="roam-viewport" ref="roamViewport">
        <div 
          class="roam-transform-layer"
          :style="{
            transform: `translate(${roamTranslate.x}px, ${roamTranslate.y}px) scale(${roamScale})`,
            transformOrigin: '0 0'
          }"
        >
          <img 
            ref="roamImg"
            :src="'/raw-image?path=' + encodeURIComponent(roamMap.fullPath)" 
            draggable="false"
            @load="onRoamImageLoad"
            @dblclick="toggleRoamFit100"
          />
        </div>
      </div>

      <!-- 漫游底部快捷切换 -->
      <div class="roam-bottom-bar">
        <div class="roam-nav-btns">
          <button class="btn-roam-nav" @click="prevRoamMap" :disabled="currentRoamIndex <= 0">
            ◀ 上一张 (Left)
          </button>
          <span class="roam-index-tip">{{ currentRoamIndex + 1 }} / {{ rawFilteredMaps.length }}</span>
          <button class="btn-roam-nav" @click="nextRoamMap" :disabled="currentRoamIndex >= rawFilteredMaps.length - 1">
            下一张 (Right) ▶
          </button>
        </div>
        <div class="roam-hint-keys">
          滚轮缩放 · 拖拽平移 · 双击 1:1/自适应 · 方向键切图 · F 键收藏 · T 键加入手牌
        </div>
      </div>
    </div>

    <!-- 模态框：导入新地图源 -->
    <div v-if="showAddSourceModal" class="modal-backdrop" @click.self="showAddSourceModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3><PixelIcon name="folder" :size="15" /> 导入地图源文件夹</h3>
          <button class="btn-close" @click="showAddSourceModal = false">✕</button>
        </div>
        <div class="modal-body">
          <p class="modal-desc">
            扫描所选目录下的地图文件并建立本地索引，不会修改原文件或路径。
          </p>
          <div class="input-with-btn">
            <input 
              v-model="newSourcePath" 
              placeholder="请输入或选择文件夹绝对路径 (如：E:\地图\GRID)" 
              @keyup.enter="confirmAddSource"
            />
            <button class="btn-browse" @click="selectNativeFolderForSource" title="调用系统文件夹选择器">
              <PixelIcon name="folder-open" :size="13" /> 浏览...
            </button>
          </div>
          <div class="source-quick-presets">
            <span class="preset-label">快捷路径:</span>
            <button class="btn-preset" @click="newSourcePath = 'E:\\地图\\GRID'">E:\地图\GRID</button>
            <button class="btn-preset" @click="newSourcePath = 'E:\\地图\\N GRID'">E:\地图\N GRID</button>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-modal-cancel" @click="showAddSourceModal = false">取消</button>
          <button class="btn-modal-confirm" @click="confirmAddSource" :disabled="!newSourcePath.trim()">确认导入</button>
        </div>
      </div>
    </div>

    <!-- 模态框：批量打标与剥离 -->
    <div v-if="showBatchTagModal" class="modal-backdrop" @click.self="showBatchTagModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3><PixelIcon name="tag" :size="12" /> 批量打标与标签管理 (已选 {{ selectedMapIds.size }} 张)</h3>
          <button class="btn-close" @click="showBatchTagModal = false">✕</button>
        </div>
        <div class="modal-body">
          <div class="batch-tag-mode">
            <label>
              <input type="radio" value="add" v-model="batchTagAction" /> 追加标签
            </label>
            <label>
              <input type="radio" value="remove" v-model="batchTagAction" /> 剥离标签
            </label>
            <label>
              <input type="radio" value="set" v-model="batchTagAction" /> 覆盖全部标签
            </label>
          </div>

          <div class="batch-custom-tag-row">
            <input 
              v-model="batchCustomTagInput" 
              placeholder="自定义输入新标签，回车加入批量列表..." 
              @keyup.enter="addCustomTagToBatch"
            />
            <button class="btn-tag-add" @click="addCustomTagToBatch" :disabled="!batchCustomTagInput.trim()">+ 加入</button>
          </div>

          <div class="batch-tag-selector">
            <div 
              v-for="t in tags" 
              :key="t.id" 
              class="tag-capsule"
              :class="{ selected: batchSelectedTags.includes(t.name) }"
              :style="{ 
                borderColor: t.color, 
                color: batchSelectedTags.includes(t.name) ? '#141414' : t.color,
                backgroundColor: batchSelectedTags.includes(t.name) ? t.color : 'transparent'
              }"
              @click="toggleBatchTagSelect(t.name)"
            >
              #{{ t.name }}
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-modal-cancel" @click="showBatchTagModal = false">取消</button>
          <button class="btn-modal-confirm" @click="applyBatchTags" :disabled="!batchSelectedTags.length">
            执行批量打标
          </button>
        </div>
      </div>
    </div>

    <!-- 模态框：移动文件到指定目录 -->
    <div v-if="showBatchMoveModal" class="modal-backdrop" @click.self="showBatchMoveModal = false">
      <div class="modal-card modal-card-wide">
        <div class="modal-header">
          <h3><PixelIcon name="box" :size="15" /> 移动文件到指定目录 (共 {{ moveTargetMapIds.length }} 张)</h3>
          <button class="btn-close" @click="showBatchMoveModal = false">✕</button>
        </div>
        <div class="modal-body">
          <div class="warning-alert">
            <div class="alert-icon"><PixelIcon name="warning" :size="18" /></div>
            <div class="alert-text">
              <strong>文件移动说明：</strong> 
              此操作将直接把选中的地图文件移动至目标目录。若目标目录存在同名文件，将自动添加 (1), (2) 序号后缀，避免覆盖。
            </div>
          </div>

          <div class="form-field">
            <label>目标物理文件夹路径：</label>
            <div class="input-with-btn">
              <input 
                v-model="batchMoveTargetDir" 
                placeholder="请输入或选择目标目录绝对路径 (如：E:\地图\GRID\酒馆)" 
              />
              <button class="btn-browse" @click="selectNativeFolderForMove"><PixelIcon name="folder-open" :size="13" /> 浏览...</button>
            </div>
          </div>

          <div class="preset-subdirs">
            <span class="preset-label">快捷分类:</span>
            <button class="btn-preset" @click="batchMoveTargetDir = 'E:\\地图\\GRID\\酒馆'">E:\地图\GRID\酒馆</button>
            <button class="btn-preset" @click="batchMoveTargetDir = 'E:\\地图\\GRID\\地牢'">E:\地图\GRID\地牢</button>
            <button class="btn-preset" @click="batchMoveTargetDir = 'E:\\地图\\GRID\\首领遭遇'">E:\地图\GRID\首领遭遇</button>
            <button class="btn-preset" @click="batchMoveTargetDir = 'E:\\地图\\GRID\\野外'">E:\地图\GRID\野外</button>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-modal-cancel" @click="showBatchMoveModal = false">取消</button>
          <button class="btn-modal-confirm btn-gold" @click="confirmPhysicalMove" :disabled="!batchMoveTargetDir.trim()">
            确认移动文件
          </button>
        </div>
      </div>
    </div>

    <!-- 模态框：地图删除确认 (支持移出收藏、索引移除与物理删除至回收站) -->
    <div v-if="showDeleteModal" class="modal-backdrop" @click.self="showDeleteModal = false">
      <div class="modal-card modal-card-wide">
        <div class="modal-header">
          <h3><PixelIcon name="trash" :size="15" /> 删除地图 (共 {{ deleteTargetMapIds.length }} 张)</h3>
          <button class="btn-close" @click="showDeleteModal = false">✕</button>
        </div>
        <div class="modal-body">
          <div class="delete-preview-list" v-if="deleteTargetMaps.length > 0">
            <div class="delete-preview-label">即将操作的地图：</div>
            <div class="delete-preview-chips">
              <span v-for="m in deleteTargetMaps.slice(0, 5)" :key="m.id" class="delete-preview-chip">
                {{ m.alias || m.diskName }}
              </span>
              <span v-if="deleteTargetMaps.length > 5" class="delete-preview-more">
                等共 {{ deleteTargetMaps.length }} 张
              </span>
            </div>
          </div>

          <div class="delete-options-grid">
            <div 
              v-if="deleteTargetHasFavorites" 
              class="delete-option-card"
              @click="executeDeleteMaps('favorite_remove')"
            >
              <div class="delete-opt-icon">☆</div>
              <div class="delete-opt-text">
                <div class="delete-opt-title">仅移出收藏</div>
                <div class="delete-opt-desc">仅取消星标收藏状态，保留软件索引与本地磁盘原文件。</div>
              </div>
            </div>

            <div 
              class="delete-option-card"
              @click="executeDeleteMaps('index')"
            >
              <div class="delete-opt-icon"><PixelIcon name="broom" :size="18" /></div>
              <div class="delete-opt-text">
                <div class="delete-opt-title">仅从软件索引移除</div>
                <div class="delete-opt-desc">清除软件内的收录记录与标签，不删除电脑上的原图片文件。</div>
              </div>
            </div>

            <div 
              class="delete-option-card danger"
              @click="executeDeleteMaps('recycle')"
            >
              <div class="delete-opt-icon"><PixelIcon name="trash" :size="18" /></div>
              <div class="delete-opt-text">
                <div class="delete-opt-title">删除原文件（移至系统回收站）</div>
                <div class="delete-opt-desc">将选中的本地磁盘文件移入 Windows 回收站，并同步清除软件索引。</div>
              </div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-modal-cancel" @click="showDeleteModal = false">取消</button>
        </div>
      </div>
    </div>

    <!-- 模态框：标签创建与颜色分配 -->
    <div v-if="showTagModal" class="modal-backdrop" @click.self="showTagModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3><PixelIcon :name="editingTag ? 'palette' : 'tag'" :size="15" /> {{ editingTag ? '编辑标签属性' : '新建标签' }}</h3>
          <button class="btn-close" @click="showTagModal = false">✕</button>
        </div>
        <div class="modal-body">
          <div class="form-field">
            <label>标签名称：</label>
            <input v-model="tagForm.name" placeholder="如：酒馆、水下、伏击、陷阱" />
          </div>

          <div class="form-field">
            <label>专属十六进制 HEX 颜色：</label>
            <div class="color-picker-row">
              <input type="color" v-model="tagForm.color" class="color-input" />
              <input type="text" v-model="tagForm.color" class="color-text-input" placeholder="#d4af37" />
              <div class="color-preview" :style="{ backgroundColor: tagForm.color }"></div>
            </div>
            <div class="preset-colors">
              <span 
                v-for="c in presetColors" 
                :key="c" 
                class="color-dot" 
                :style="{ backgroundColor: c }"
                @click="tagForm.color = c"
                :title="c"
              ></span>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button v-if="editingTag" class="btn-modal-danger" @click="deleteCurrentTag">删除此标签</button>
          <button class="btn-modal-cancel" @click="showTagModal = false">取消</button>
          <button class="btn-modal-confirm" @click="saveTagForm" :disabled="!tagForm.name.trim()">
            {{ editingTag ? '保存修改' : '创建标签' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 模态框：系统设置与偏好 (包含明亮背景色与标签规则) -->
    <div v-if="showSettingsModal" class="modal-backdrop" @click.self="showSettingsModal = false">
      <div class="modal-card modal-settings">
        <div class="modal-header">
          <div class="modal-title-wrap">
            <PixelIcon class="modal-icon" name="gear" :size="16" />
            <h3>系统与应用设置</h3>
          </div>
          <button class="btn-close" @click="showSettingsModal = false">✕</button>
        </div>

        <!-- 设置标签页导航 -->
        <div class="settings-tabs">
          <button 
            class="settings-tab-btn" 
            :class="{ active: settingsActiveTab === 'appearance' }"
            @click="settingsActiveTab = 'appearance'"
          >
            <PixelIcon name="palette" :size="13" /> 界面外观与底色
          </button>
          <button 
            class="settings-tab-btn" 
            :class="{ active: settingsActiveTab === 'tags' }"
            @click="settingsActiveTab = 'tags'"
          >
            <PixelIcon name="tag" :size="13" /> 标签维度勾选规则
          </button>
        </div>

        <div class="settings-content">
          <!-- ① 界面外观与底色 -->
          <div v-if="settingsActiveTab === 'appearance'" class="settings-pane">
            <div class="settings-section">
              <label class="settings-heading">界面底色主题方案</label>
              <p class="settings-desc">可切换暗夜黑或羊皮纸浅色背景风格。</p>
              
              <div class="theme-picker-grid">
                <div 
                  class="theme-card dark" 
                  :class="{ active: settings.theme === 'dark-gold' }"
                  @click="updateSettings({ theme: 'dark-gold' })"
                >
                  <div class="theme-preview dark-gold-preview">
                    <div class="preview-bar"></div>
                    <div class="preview-box"></div>
                  </div>
                  <div class="theme-info">
                    <div class="theme-name">暗夜炭黑 (Dark Gold)</div>
                    <div class="theme-sub">深色炭黑背景与淡金高光</div>
                  </div>
                  <div class="theme-radio">{{ settings.theme === 'dark-gold' ? '● 当前激活' : '○ 选择' }}</div>
                </div>

                <div 
                  class="theme-card light" 
                  :class="{ active: settings.theme === 'parchment-light' }"
                  @click="updateSettings({ theme: 'parchment-light' })"
                >
                  <div class="theme-preview parchment-preview">
                    <div class="preview-bar"></div>
                    <div class="preview-box"></div>
                  </div>
                  <div class="theme-info">
                    <div class="theme-name">羊皮纸明亮 (Parchment Light)</div>
                    <div class="theme-sub">浅色羊皮纸底色与柔和暗金</div>
                  </div>
                  <div class="theme-radio">{{ settings.theme === 'parchment-light' ? '● 当前激活' : '○ 选择' }}</div>
                </div>
              </div>
            </div>

            <div class="settings-section">
              <label class="settings-heading">默认卡片网格尺寸</label>
              <div class="settings-slider-row">
                <input 
                  type="range" 
                  min="180" 
                  max="380" 
                  step="10" 
                  v-model.number="cardMinSize" 
                />
                <span class="slider-val-badge">{{ cardMinSize }} px</span>
              </div>
            </div>

            <div class="settings-section">
              <label class="settings-heading">索引数据备份与恢复</label>
              <p class="settings-desc">导出或恢复本地索引库（包含地图别名、自定义标签、收藏夹与临时手牌记录，不含原图文件）。</p>
              <div class="backup-actions-row">
                <button class="btn-secondary" @click="exportBackupJson">💾 导出索引备份 (.json)</button>
                <button class="btn-secondary" @click="$refs.backupFileInput.click()">📥 导入恢复备份</button>
                <input 
                  ref="backupFileInput"
                  type="file" 
                  accept=".json" 
                  style="display:none" 
                  @change="importBackupJson"
                />
              </div>
            </div>
          </div>

          <!-- ② 专属标签勾选规则 -->
          <div v-if="settingsActiveTab === 'tags'" class="settings-pane">
            <div class="settings-section">
              <label class="settings-heading">标签维度选择规则（单选 / 复选）</label>
              <p class="settings-desc">配置右侧面板中网格、时段与天气标签的选取规则。单选模式下，点击同维度新标签将自动替换现有选项。</p>

              <div class="toggle-rule-list">
                <div class="toggle-rule-item">
                  <div class="rule-text">
                    <span class="rule-title">网格标签 (有网格 / 无网格)</span>
                    <span class="rule-hint">默认单选互斥。勾选“有网格”会自动取消“无网格”，并同步更新网格规格。</span>
                  </div>
                  <label class="switch">
                    <input 
                      type="checkbox" 
                      :checked="settings.multiGridTag"
                      @change="updateSettings({ multiGridTag: $event.target.checked })"
                    />
                    <span class="slider round"></span>
                  </label>
                  <span class="rule-status">{{ settings.multiGridTag ? '允许复选' : '互斥单选' }}</span>
                </div>

                <div class="toggle-rule-item">
                  <div class="rule-text">
                    <span class="rule-title">时段标签 (白天 / 黑夜 / 黄昏 / 正午 / 黎明)</span>
                    <span class="rule-hint">默认单选互斥。切换时段（如由白天切为黑夜）会自动取消上一时段。</span>
                  </div>
                  <label class="switch">
                    <input 
                      type="checkbox" 
                      :checked="settings.multiTimeTag"
                      @change="updateSettings({ multiTimeTag: $event.target.checked })"
                    />
                    <span class="slider round"></span>
                  </label>
                  <span class="rule-status">{{ settings.multiTimeTag ? '允许复选' : '互斥单选' }}</span>
                </div>

                <div class="toggle-rule-item">
                  <div class="rule-text">
                    <span class="rule-title">天气标签 (风 / 雪 / 雨 / 云 / 阴 / 晴)</span>
                    <span class="rule-hint">默认单选互斥。在 6 种气候中单选 1 种环境特征，开启后可多选。</span>
                  </div>
                  <label class="switch">
                    <input 
                      type="checkbox" 
                      :checked="settings.multiWeatherTag"
                      @change="updateSettings({ multiWeatherTag: $event.target.checked })"
                    />
                    <span class="slider round"></span>
                  </label>
                  <span class="rule-status">{{ settings.multiWeatherTag ? '允许复选' : '互斥单选' }}</span>
                </div>
              </div>
            </div>
          </div>

        </div>

        <div class="modal-footer">
          <button class="btn-modal-confirm" @click="showSettingsModal = false">确定完成</button>
        </div>
      </div>
    </div>

    <!-- 模态框：指南与关于（统一归纳 Atlas VTT 中文指南、作者信息与免责声明） -->
    <div v-if="showGuideModal" class="modal-backdrop" @click.self="showGuideModal = false">
      <div class="modal-card modal-settings modal-guide">
        <div class="modal-header">
          <div class="modal-title-wrap">
            <PixelIcon class="modal-icon" name="scroll" :size="16" />
            <h3>指南、作者与免责声明</h3>
          </div>
          <button class="btn-close" @click="showGuideModal = false">✕</button>
        </div>

        <div class="settings-tabs">
          <button
            class="settings-tab-btn"
            :class="{ active: guideActiveTab === 'atlas' }"
            @click="guideActiveTab = 'atlas'"
          >
            <PixelIcon name="compass" :size="13" /> Atlas VTT 联动指南
          </button>
          <button
            class="settings-tab-btn"
            :class="{ active: guideActiveTab === 'author' }"
            @click="guideActiveTab = 'author'"
          >
            <PixelIcon name="bird" :size="13" /> 作者信息与社群
          </button>
          <button
            class="settings-tab-btn"
            :class="{ active: guideActiveTab === 'disclaimer' }"
            @click="guideActiveTab = 'disclaimer'"
          >
            <PixelIcon name="warning" :size="13" /> 免责声明与合规
          </button>
        </div>

        <div class="settings-content">
          <!-- ① Atlas VTT 详细中文指南 -->
          <div v-if="guideActiveTab === 'atlas'" class="settings-pane guide-pane">
            <div class="guide-banner">
              <div class="guide-banner-title">Atlas VTT × MapDeck 联动工作流</div>
              <p class="guide-banner-desc">
                <strong>Atlas VTT</strong> 是 Obsidian 的免费开源、本地优先（Local-First）虚拟桌面插件，支持 D&amp;D、Pathfinder、战锤等任意跑团规则。所有场景与数据均保存在本地仓库的 <code>atlas-vtt/</code> 目录中，无需强制订阅或云端账号。
              </p>
            </div>

            <div class="guide-section">
              <div class="guide-section-title">1. MapDeck 挑图 → Atlas VTT 建图三步法</div>
              <ol class="guide-list">
                <li><strong>筛选与暂存</strong>：在 MapDeck 中利用网格、时段、天气等标签筛选地图，或按 <code>T</code> 将多张备选地图放入「临时手牌」。</li>
                <li><strong>复制维基链接</strong>：在右侧属性栏点击 <strong>「复制 Atlas VTT 维基链接」</strong>（或在手牌栏批量复制），生成 <code>[[文件名]]</code> 格式链接。</li>
                <li><strong>创建场景</strong>：在 Obsidian 中点击左侧边栏 <strong>Atlas VTT 图标</strong>（或按 <code>Ctrl/Cmd + P</code> 搜索 <code>Atlas VTT: Open Asset Manager</code>），粘贴文件名定位素材并点击 <strong>Create scene</strong>。</li>
              </ol>
            </div>

            <div class="guide-section">
              <div class="guide-section-title">2. Atlas VTT 核心功能详解</div>
              <div class="guide-feature-grid">
                <div class="guide-feature-card">
                  <div class="guide-feature-name">场景与网格 (Scenes &amp; Grids)</div>
                  <p>支持导入 JPG/PNG 地图，提供<strong>方格（Square）</strong>与<strong>六角格（Hex）</strong>手动对齐或自动网格检测；支持在大地图中嵌套子地图与 Markdown 笔记图钉（Pins）。</p>
                </div>
                <div class="guide-feature-card">
                  <div class="guide-feature-name">战争迷雾 (Fog of War)</div>
                  <p>支持<strong>画笔</strong>、<strong>矩形</strong>（按住 <code>Shift</code> 为正方形）、<strong>多边形</strong>（<code>Enter</code>/双击闭合，<code>Backspace</code> 撤回节点，<code>Esc</code> 取消）、<strong>套索</strong>、<strong>单元格</strong>及<strong>房间自动填充</strong>（需先绘制墙体），并支持一键全覆盖或清除。</p>
                </div>
                <div class="guide-feature-card">
                  <div class="guide-feature-name">墙体与动态光照 (Walls &amp; Lighting)</div>
                  <p>可在场景中绘制阻挡视线的墙体与可交互门（Doors）。开启玩家视野限制后，玩家仅能看到其所控棋子视线（Line of Sight）范围内的区域。</p>
                </div>
                <div class="guide-feature-card">
                  <div class="guide-feature-name">棋子与遭遇 (Tokens &amp; Encounters)</div>
                  <p>拖放角色或怪物立绘，调整尺寸并编组为可复用的<strong>遭遇（Encounters）</strong>；支持关联本地笔记与 <em>Fantasy Statblocks</em> 属性卡、血量/资源条追踪及先攻表。</p>
                </div>
                <div class="guide-feature-card">
                  <div class="guide-feature-name">双屏玩家视图 (Player View)</div>
                  <p>点击场景标签页的<strong>眼睛图标</strong>或按 <code>Space</code> 选择 <em>Send Current Map to Player View</em>，即可投屏到副屏或电视（自动隐藏 GM 笔记、未揭示迷雾与隐藏棋子）；支持 <em>Freeze Player Camera</em> 冻结玩家视角。</p>
                </div>
                <div class="guide-feature-card">
                  <div class="guide-feature-name">远程联机 (Atlas Connect)</div>
                  <p>配合社区扩展 <strong>Connect for Atlas VTT</strong>，可直接从本地仓库生成联机邀请链接，远程玩家通过浏览器或 Obsidian 客户端即可加入同步对战。</p>
                </div>
              </div>
            </div>

            <div class="guide-section">
              <div class="guide-section-title">3. Atlas VTT 常用快捷键速查</div>
              <div class="shortcut-grid">
                <div class="shortcut-item"><kbd>Space</kbd><span>打开场景指令菜单</span></div>
                <div class="shortcut-item"><kbd>D</kbd><span>切换 Session View（预览玩家视角）</span></div>
                <div class="shortcut-item"><kbd>F</kbd><span>开启/切换战争迷雾工具（添加/擦除）</span></div>
                <div class="shortcut-item"><kbd>E</kbd><span>直接切换至迷雾橡皮擦</span></div>
                <div class="shortcut-item"><kbd>,</kbd> / <kbd>.</kbd><span>缩小 / 放大迷雾画笔尺寸</span></div>
                <div class="shortcut-item"><kbd>Ctrl / Cmd</kbd><span>按住可临时禁用墙体/网格自动吸附</span></div>
                <div class="shortcut-item"><kbd>Ctrl/Cmd + P</kbd><span>输入 <code>Atlas VTT:</code> 打开内置 Documentation</span></div>
              </div>
            </div>
          </div>

          <!-- ② 作者信息与社群 -->
          <div v-if="guideActiveTab === 'author'" class="settings-pane about-pane">
            <div class="about-hero">
              <div class="author-badge-icon"><img class="author-logo-img" src="./assets/nogubird-icon.png" alt="不咕鸟" /></div>
              <div class="author-info">
                <div class="author-title">MapDeck · 不咕鸟地图管理</div>
                <div class="author-name">软件与战役框架作者：<strong>不咕鸟（哈基米德）</strong></div>
                <div class="author-quote">“本地优先的 TTRPG 跑团地图管理与备战工具。欢迎直接联系或加群讨论模组、规则、造轮子与修 BUG。”</div>
              </div>
            </div>

            <div class="contact-card-grid">
              <div class="contact-card">
                <div class="contact-header">
                  <PixelIcon class="contact-icon" name="phone" :size="15" />
                  <span class="contact-label">作者联系方式</span>
                </div>
                <div class="contact-val">13308009593</div>
                <button class="btn-copy-chip" @click="copyText('13308009593', '已复制联系方式：13308009593')"><PixelIcon name="clipboard" :size="12" /> 复制</button>
              </div>

              <div class="contact-card">
                <div class="contact-header">
                  <PixelIcon class="contact-icon" name="chat" :size="15" />
                  <span class="contact-label">不咕鸟创作交流群 (QQ)</span>
                </div>
                <div class="contact-val">261751459</div>
                <button class="btn-copy-chip" @click="copyText('261751459', '已复制交流群号：261751459')"><PixelIcon name="clipboard" :size="12" /> 复制群号</button>
              </div>

              <div class="contact-card">
                <div class="contact-header">
                  <PixelIcon class="contact-icon" name="dice" :size="15" />
                  <span class="contact-label">成都秘密基地TRPG俱乐部群 (QQ)</span>
                </div>
                <div class="contact-val">691707475</div>
                <button class="btn-copy-chip" @click="copyText('691707475', '已复制俱乐部群号：691707475')"><PixelIcon name="clipboard" :size="12" /> 复制群号</button>
              </div>

              <div class="contact-card">
                <div class="contact-header">
                  <PixelIcon class="contact-icon" name="globe" :size="15" />
                  <span class="contact-label">成都秘密基地TRPG俱乐部网址</span>
                </div>
                <div class="contact-val link-style" @click="openExternalUrl('http://nogubird.top')">nogubird.top ↗</div>
                <div class="contact-actions">
                  <button class="btn-copy-chip" @click="copyText('http://nogubird.top', '已复制俱乐部网址')"><PixelIcon name="clipboard" :size="12" /> 复制网址</button>
                  <button class="btn-copy-chip" @click="openExternalUrl('http://nogubird.top')"><PixelIcon name="link" :size="12" /> 浏览器打开</button>
                </div>
              </div>

              <div class="contact-card wide power-card">
                <div class="contact-header">
                  <PixelIcon class="contact-icon" name="zap" :size="15" />
                  <span class="contact-label">自愿赞赏支持 (爱发电)</span>
                </div>
                <div class="contact-val link-style" @click="openExternalUrl('https://ifdian.net/a/nogubird')">https://ifdian.net/a/nogubird ↗</div>
                <div class="contact-actions">
                  <button class="btn-copy-chip" @click="copyText('https://ifdian.net/a/nogubird', '已复制爱发电赞助链接')"><PixelIcon name="clipboard" :size="12" /> 复制链接</button>
                  <button class="btn-copy-chip btn-power" @click="openExternalUrl('https://ifdian.net/a/nogubird')"><PixelIcon name="coffee" :size="12" /> 前往支持</button>
                </div>
              </div>

              <div class="contact-card wide donate-qr-card">
                <div class="donate-qr-wrap">
                  <img class="donate-qr-img" src="./assets/wechat-donate-qr.png" alt="微信赞赏码" />
                </div>
                <div class="donate-qr-info">
                  <div class="contact-header">
                    <PixelIcon class="contact-icon" name="coffee" :size="15" />
                    <span class="contact-label">微信赞赏码</span>
                  </div>
                  <div class="donate-qr-text">自愿赞赏，感谢支持不咕鸟创作，欢迎反馈和聊天</div>
                  <div class="donate-qr-sub">所有工具功能完全免费开源，赞赏仅用于支持作者持续维护与更新。</div>
                </div>
              </div>
            </div>
          </div>

          <!-- ③ 免责声明与合规说明 -->
          <div v-if="guideActiveTab === 'disclaimer'" class="settings-pane guide-pane">
            <div class="disclaimer-card">
              <div class="disclaimer-title">一、开源协议声明（GNU GPL-3.0）</div>
              <p>本项目（MapDeck / 不咕鸟地图管理）基于 <strong>GNU General Public License v3.0（GPL-3.0）</strong> 开源协议发布。您可以自由使用、学习、修改与再分发本软件；但任何基于本项目的修改版本或衍生作品在对外发布或分发时，<strong>必须同样采用 GPL-3.0 协议开源全部源码</strong>，且<strong>必须保留原作者（不咕鸟 / 哈基米德）的原始版权声明、作者署名与本协议文本</strong>，严禁闭源套壳或抹除作者归属标识。</p>
            </div>

            <div class="disclaimer-card">
              <div class="disclaimer-title">二、软件性质与纯本地运行声明</div>
              <p>MapDeck 是一款免费分享给跑团爱好者的本地桌面辅助工具，仅提供本地文件夹扫描、缩略图缓存、标签索引与维基链接复制功能。本软件<strong>不内置、不提供、不分发任何受版权保护的商业地图、模组或美术素材</strong>，也不会向任何外部服务器上传或收集用户的本地文件与隐私数据。</p>
            </div>

            <div class="disclaimer-card">
              <div class="disclaimer-title">三、地图素材版权与合规使用</div>
              <p>用户通过本工具导入、浏览或整理的所有地图图片、PDF 与压缩包均由用户自行准备，其知识产权归原画师、作者或出版方所有。请严格遵守原素材的授权范围（如个人非商用、CC 协议或正版购买许可），<strong>切勿将受版权保护的第三方素材随软件打包分发或用于商业牟利</strong>。因用户自行导入或传播第三方素材引发的版权纠纷，由使用者本人承担全部责任。</p>
            </div>

            <div class="disclaimer-card">
              <div class="disclaimer-title">四、第三方生态独立性说明</div>
              <p>本工具提供的 <code>[[文件名]]</code> 维基链接复制与相关使用指南，仅用于方便用户配合 <strong>Obsidian</strong> 及第三方开源插件 <strong>Atlas VTT</strong> 使用。MapDeck 与 Obsidian、Atlas VTT 官方无任何隶属、代理或商业授权关系，相关第三方软件与插件的商标及著作权归其各自开发者所有。</p>
            </div>

            <div class="disclaimer-card">
              <div class="disclaimer-title">五、免费分享与自愿赞赏说明</div>
              <p>本工具向所有跑团玩家免费开放使用，不设任何付费功能锁、会员门槛或强制收费。软件内附带的「爱发电」等打赏渠道仅代表用户对作者个人业余开发与维护工作的<strong>完全自愿、无对价的赠与支持</strong>，不构成软件售卖、商业许可或定制服务合同。</p>
            </div>

            <div class="disclaimer-card">
              <div class="disclaimer-title">六、责任限制</div>
              <p>本软件按“现状（AS IS）”提供，不作任何明示或暗示的担保。对于因硬件环境、第三方软件兼容性或用户主动执行文件删除/移动等操作导致的数据损失，作者不承担连带赔偿责任，建议在进行批量文件管理前妥善备份重要地图源。</p>
            </div>
          </div>
        </div>

        <div class="modal-footer">
          <button class="btn-modal-confirm" @click="showGuideModal = false">我已知晓</button>
        </div>
      </div>
    </div>

    <!-- 全局 Toast 提示通知 -->
    <transition name="toast-fade">
      <div v-if="toastMessage" class="toast-bar">
        <PixelIcon class="toast-icon" name="sparkles" :size="14" />
        <span class="toast-text">{{ toastMessage }}</span>
      </div>
    </transition>
  </div>
</template>

<script>
import PixelIcon from './components/PixelIcon.vue';
// 极轻量常见汉字拼音首字母映射算法
const PINYIN_DICT = {
  '酒': 'j', '馆': 'g', '地': 'd', '牢': 'l', '战': 'z', '备': 'b',
  '紧': 'j', '急': 'j', '水': 's', '下': 'x', '森': 's', '林': 'l',
  '城': 'c', '市': 's', '街': 'j', '道': 'd', '废': 'f', '墟': 'x',
  '遗': 'y', '迹': 'j', '洞': 'd', '穴': 'x', '墓': 'm', '神': 's',
  '殿': 'd', '荒': 'h', '野': 'y', '沼': 'z', '泽': 'z', '雪': 'x',
  '原': 'y', '海': 'h', '岛': 'd', '港': 'g', '口': 'k', '山': 's',
  '谷': 'g', '桥': 'q', '塔': 't', '室': 's', '厅': 't', '房': 'f'
};

function getSearchPinyinInitials(str) {
  if (!str) return '';
  let res = '';
  for (let i = 0; i < str.length; i++) {
    const ch = str[i];
    if (PINYIN_DICT[ch]) {
      res += PINYIN_DICT[ch];
    } else if (/[a-zA-Z0-9]/.test(ch)) {
      res += ch.toLowerCase();
    }
  }
  return res;
}

// 提取变体基底名称（如 Bandit-Den-Day / Bandit-Den-Night -> Bandit-Den）
function extractBaseVariantName(name) {
  if (!name) return '';
  let clean = name.toLowerCase().replace(/\.[a-z0-9]+$/, '');
  // 去除常见变体特征词
  clean = clean.replace(/[-_ ]*(day|night|rain|snow|winter|fog|sunset|dawn|blood|toxic|acid|autumn|summer|grid|gridded|no[-_ ]?grid|nogrid|n[-_ ]?grid|\d{1,3}\s*x\s*\d{1,3}|mappublic|public|v\d+)/gi, '');
  clean = clean.replace(/[-_ ]+$/, '').trim();
  return clean || name;
}

const GRID_TAGS = [
  { name: '有网格', icon: 'grid-on' },
  { name: '无网格', icon: 'grid-off' }
];

const TIME_TAGS = [
  { name: '黎明', icon: 'sunrise' },
  { name: '白天', icon: 'sun' },
  { name: '正午', icon: 'noon' },
  { name: '黄昏', icon: 'sunset' },
  { name: '黑夜', icon: 'moon' }
];

const WEATHER_TAGS = [
  { name: '晴', icon: 'sun' },
  { name: '阴', icon: 'cloud-sun' },
  { name: '云', icon: 'cloud' },
  { name: '雨', icon: 'rain' },
  { name: '雪', icon: 'snow' },
  { name: '风', icon: 'wind' }
];

const ALL_STRUCTURED_TAG_NAMES = new Set([
  '有网格', '无网格',
  '黎明', '白天', '正午', '黄昏', '黑夜',
  '晴', '阴', '云', '雨', '雪', '风'
]);

export default {
  components: { PixelIcon },
  data() {
    return {
      sources: [],
      tags: [],
      maps: {},
      favoriteIds: [],
      stashIds: [],

      // 工具偏好设置
      showSettingsModal: false,
      settingsActiveTab: 'appearance',
      // 指南、作者与免责声明弹窗
      showGuideModal: false,
      guideActiveTab: 'atlas',
      settings: {
        theme: 'parchment-light',
        cardSize: 240,
        tagLogic: 'AND',
        multiGridTag: false,
        multiTimeTag: false,
        multiWeatherTag: false
      },

      GRID_TAGS,
      TIME_TAGS,
      WEATHER_TAGS,

      // 视图控制
      currentSpecialView: 'ALL', // 'ALL', 'FAVORITES', 'STASH'
      selectedSourceId: null,

      // 分面过滤器
      gridFilter: 'ALL', // 'ALL', 'GRID', 'N_GRID'
      shapeFilter: 'ALL', // 'ALL', 'SQUARE', 'LANDSCAPE', 'PORTRAIT'
      sizeScaleFilter: 'ALL', // 'ALL', 'SMALL', 'MEDIUM', 'LARGE'
      tagLogic: 'AND', // 'AND', 'OR'
      selectedTags: [],
      searchKeyword: '',

      // 变体折叠控制
      isGroupingVariants: true,

      // 界面偏好
      cardMinSize: 240,
      imageFitMode: 'contain',
      sortBy: 'default',

      // 活跃与选中状态
      activeMap: null,
      customTagInput: '',
      batchCustomTagInput: '',
      isScanning: false,
      currentLimit: 72,

      // 临时手牌抽屉
      showStashDrawer: false,

      // 批量选择
      isBatchMode: false,
      selectedMapIds: new Set(),
      lastClickedMapId: null,

      // 矩形框选
      isBoxSelecting: false,
      boxStartPoint: { x: 0, y: 0 },
      boxCurrentPoint: { x: 0, y: 0 },

      // 拖拽投放状态
      draggingMapIds: [],
      dragOverTarget: { type: null, id: null },

      // 右键快捷菜单
      contextMenu: { visible: false, x: 0, y: 0, map: null, batchCount: 0 },

      // 缩放漫游画布
      roamMap: null,
      roamScale: 1,
      roamTranslate: { x: 0, y: 0 },
      isRoamDragging: false,
      roamDragStart: { x: 0, y: 0 },
      roamImageNatural: { width: 0, height: 0 },

      // 模态框
      showAddSourceModal: false,
      newSourcePath: '',
      showBatchTagModal: false,
      batchTagAction: 'add',
      batchSelectedTags: [],
      showBatchMoveModal: false,
      batchMoveTargetDir: '',
      moveTargetMapIds: [],
      showDeleteModal: false,
      deleteTargetMapIds: [],
      showTagModal: false,
      editingTag: null,
      tagForm: { name: '', color: '#d4af37' },
      presetColors: [
        '#d4af37', '#e5c07b', '#e06c75', '#98c379', 
        '#56b6c2', '#61afef', '#c678dd', '#ff9800', 
        '#f44336', '#4caf50', '#00bcd4', '#9c27b0'
      ],

      // Toast 提示
      toastMessage: '',
      toastTimer: null
    };
  },

  computed: {
    totalMapsCount() {
      return Object.keys(this.maps).length;
    },

    // 手牌地图列表
    stashMaps() {
      return this.stashIds.map(id => this.maps[id]).filter(Boolean);
    },

    deleteTargetMaps() {
      return this.deleteTargetMapIds.map(id => this.maps[id]).filter(Boolean);
    },

    deleteTargetHasFavorites() {
      return this.deleteTargetMapIds.some(id => this.favoriteIds.includes(id));
    },

    // 标签匹配统计
    tagCounts() {
      const counts = {};
      const allMaps = Object.values(this.maps);
      for (const m of allMaps) {
        if (m.tags && Array.isArray(m.tags)) {
          for (const t of m.tags) {
            counts[t] = (counts[t] || 0) + 1;
          }
        }
      }
      return counts;
    },

    // 原始过滤后的单图列表
    rawFilteredMaps() {
      let list = Object.values(this.maps);

      // 特殊视图过滤
      if (this.currentSpecialView === 'FAVORITES') {
        const favSet = new Set(this.favoriteIds);
        list = list.filter(m => favSet.has(m.id));
      } else if (this.currentSpecialView === 'STASH') {
        const stashSet = new Set(this.stashIds);
        list = list.filter(m => stashSet.has(m.id));
      }

      // 来源文件夹过滤
      if (this.selectedSourceId && this.currentSpecialView === 'ALL') {
        list = list.filter(m => m.sourceId === this.selectedSourceId);
      }

      // 网格规格过滤
      if (this.gridFilter === 'GRID') {
        list = list.filter(m => m.isGrid);
      } else if (this.gridFilter === 'N_GRID') {
        list = list.filter(m => !m.isGrid);
      }

      // 长宽比形状分面过滤
      if (this.shapeFilter !== 'ALL') {
        list = list.filter(m => {
          if (!m.dimensions) return true;
          const parts = m.dimensions.toLowerCase().split('x');
          if (parts.length === 2) {
            const w = parseFloat(parts[0]);
            const h = parseFloat(parts[1]);
            if (!isNaN(w) && !isNaN(h) && w > 0 && h > 0) {
              const ratio = w / h;
              if (this.shapeFilter === 'SQUARE') return ratio >= 0.85 && ratio <= 1.15;
              if (this.shapeFilter === 'LANDSCAPE') return ratio > 1.15;
              if (this.shapeFilter === 'PORTRAIT') return ratio < 0.85;
            }
          }
          return true;
        });
      }

      // 面积规模分面过滤
      if (this.sizeScaleFilter !== 'ALL') {
        list = list.filter(m => {
          if (!m.dimensions) return true;
          const parts = m.dimensions.toLowerCase().split('x');
          if (parts.length === 2) {
            const maxDim = Math.max(parseFloat(parts[0]) || 0, parseFloat(parts[1]) || 0);
            if (this.sizeScaleFilter === 'SMALL') return maxDim > 0 && maxDim < 20;
            if (this.sizeScaleFilter === 'MEDIUM') return maxDim >= 20 && maxDim <= 35;
            if (this.sizeScaleFilter === 'LARGE') return maxDim > 35;
          }
          return true;
        });
      }

      // 多标签复合过滤 (AND / OR)
      if (this.selectedTags.length > 0) {
        if (this.tagLogic === 'AND') {
          list = list.filter(m => m.tags && this.selectedTags.every(t => m.tags.includes(t)));
        } else {
          list = list.filter(m => m.tags && this.selectedTags.some(t => m.tags.includes(t)));
        }
      }

      // 模糊搜索与拼音首字母检索
      if (this.searchKeyword.trim()) {
        const kw = this.searchKeyword.toLowerCase().trim();
        list = list.filter(m => {
          const alias = (m.alias || '').toLowerCase();
          const disk = (m.diskName || '').toLowerCase();
          const dim = (m.dimensions || '').toLowerCase();
          const cat = (m.category || '').toLowerCase();

          if (alias.includes(kw) || disk.includes(kw) || dim.includes(kw) || cat.includes(kw)) {
            return true;
          }
          const pyAlias = getSearchPinyinInitials(m.alias);
          const pyCat = getSearchPinyinInitials(m.category);
          return pyAlias.includes(kw) || pyCat.includes(kw);
        });
      }

      // 排序
      if (this.sortBy === 'name-asc') {
        list.sort((a, b) => (a.alias || a.diskName).localeCompare(b.alias || b.diskName));
      } else if (this.sortBy === 'name-desc') {
        list.sort((a, b) => (b.alias || b.diskName).localeCompare(a.alias || a.diskName));
      } else if (this.sortBy === 'size-desc') {
        list.sort((a, b) => (b.size || 0) - (a.size || 0));
      } else if (this.sortBy === 'size-asc') {
        list.sort((a, b) => (a.size || 0) - (b.size || 0));
      } else if (this.sortBy === 'mtime-desc') {
        list.sort((a, b) => (b.mtime || 0) - (a.mtime || 0));
      }

      return list;
    },

    // 变体堆叠归组后的项目列表
    displayedGroupItems() {
      if (!this.isGroupingVariants) {
        return this.rawFilteredMaps.map(m => ({
          id: m.id,
          primaryMap: m,
          activeVariant: m,
          variants: [m]
        }));
      }

      const groups = new Map();
      for (const m of this.rawFilteredMaps) {
        const baseKey = (m.category || '') + '___' + extractBaseVariantName(m.diskName);
        if (!groups.has(baseKey)) {
          groups.set(baseKey, {
            id: m.id,
            primaryMap: m,
            activeVariant: m,
            variants: [m]
          });
        } else {
          groups.get(baseKey).variants.push(m);
        }
      }
      return Array.from(groups.values());
    },

    // 虚拟分页切片渲染项
    visibleItems() {
      return this.displayedGroupItems.slice(0, this.currentLimit);
    },

    hasMoreItems() {
      return this.currentLimit < this.displayedGroupItems.length;
    },

    // 当前漫游地图在单图中的索引
    currentRoamIndex() {
      if (!this.roamMap) return -1;
      return this.rawFilteredMaps.findIndex(m => m.id === this.roamMap.id);
    },

    // 漫游时同组变体集合
    currentRoamGroupVariants() {
      if (!this.roamMap) return [];
      const baseKey = extractBaseVariantName(this.roamMap.diskName);
      return Object.values(this.maps).filter(m => 
        m.category === this.roamMap.category && 
        extractBaseVariantName(m.diskName) === baseKey
      );
    },

    // 过滤出该地图绑定的非专属结构化的通用主题标签
    generalTagsForActiveMap() {
      if (!this.activeMap || !this.activeMap.tags) return [];
      return this.activeMap.tags.filter(t => !ALL_STRUCTURED_TAG_NAMES.has(t));
    },

    availableTagsForActiveMap() {
      if (!this.activeMap) return [];
      const current = this.activeMap.tags || [];
      return this.tags.filter(t => !current.includes(t.name) && !ALL_STRUCTURED_TAG_NAMES.has(t.name));
    },

    selectionBoxRect() {
      const x1 = Math.min(this.boxStartPoint.x, this.boxCurrentPoint.x);
      const y1 = Math.min(this.boxStartPoint.y, this.boxCurrentPoint.y);
      const x2 = Math.max(this.boxStartPoint.x, this.boxCurrentPoint.x);
      const y2 = Math.max(this.boxStartPoint.y, this.boxCurrentPoint.y);
      return {
        left: x1,
        top: y1,
        width: Math.max(0, x2 - x1),
        height: Math.max(0, y2 - y1)
      };
    }
  },

  watch: {
    displayedGroupItems() {
      this.currentLimit = 72;
      if (this.$refs.viewport) {
        this.$refs.viewport.scrollTop = 0;
      }
    }
  },

  mounted() {
    this.loadInitialData();
    window.addEventListener('keydown', this.handleKeyDown);
    window.addEventListener('click', this.closeContextMenu);
  },

  beforeUnmount() {
    window.removeEventListener('keydown', this.handleKeyDown);
    window.removeEventListener('click', this.closeContextMenu);
  },

  methods: {
    showToast(msg, duration = 2500) {
      this.toastMessage = msg;
      clearTimeout(this.toastTimer);
      this.toastTimer = setTimeout(() => {
        this.toastMessage = '';
      }, duration);
    },

    async loadInitialData() {
      try {
        const res = await fetch('/api/data');
        const data = await res.json();
        this.sources = data.sources || [];
        this.tags = data.tags || [];
        this.maps = data.maps || {};
        this.favoriteIds = data.favorites || [];
        this.stashIds = data.stash || [];

        if (data.settings) {
          if (data.settings.cardSize) this.cardMinSize = data.settings.cardSize;
          if (data.settings.tagLogic) this.tagLogic = data.settings.tagLogic;
        }

        if (this.sources.length === 0) {
          const defRes = await fetch('/api/sources/init-defaults', { method: 'POST' });
          const defData = await defRes.json();
          if (defData.initialized) {
            await this.reloadStore();
          }
        }
      } catch (err) {
        console.error('Failed to load data:', err);
      }
    },

    async reloadStore() {
      const res = await fetch('/api/data');
      const data = await res.json();
      this.sources = data.sources || [];
      this.tags = data.tags || [];
      this.maps = data.maps || {};
      this.favoriteIds = data.favorites || [];
      this.stashIds = data.stash || [];
      if (data.settings) {
        this.settings = { ...this.settings, ...data.settings };
      }
    },

    setSpecialView(view) {
      this.currentSpecialView = view;
      this.selectedSourceId = null;
      this.currentLimit = 72;
    },

    selectSource(sourceId) {
      this.currentSpecialView = 'ALL';
      this.selectedSourceId = sourceId;
      this.currentLimit = 72;
    },

    // 收藏切换
    async toggleFavorite(mapId) {
      try {
        const res = await fetch('/api/favorites', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mapId })
        });
        const data = await res.json();
        this.favoriteIds = data.favorites || [];
        const isFav = this.favoriteIds.includes(mapId);
        this.showToast(isFav ? '⭐ 已加入收藏' : '已从收藏中移除');
      } catch (e) {
        console.error(e);
      }
    },

    // 临时手牌切换
    async toggleStash(mapId) {
      try {
        const res = await fetch('/api/stash', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mapIds: [mapId], action: 'toggle' })
        });
        const data = await res.json();
        this.stashIds = data.stash || [];
        const inStash = this.stashIds.includes(mapId);
        this.showToast(inStash ? '🃏 已加入临时手牌' : '已从手牌中移出');
      } catch (e) {
        console.error(e);
      }
    },

    async batchAddToStash() {
      const ids = Array.from(this.selectedMapIds);
      if (!ids.length) return;
      try {
        const res = await fetch('/api/stash', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mapIds: ids, action: 'add' })
        });
        const data = await res.json();
        this.stashIds = data.stash || [];
        this.showToast(`已将 ${ids.length} 张地图加入临时手牌`);
        this.clearSelection();
      } catch (e) {
        console.error(e);
      }
    },

    async clearStash() {
      if (!confirm('确认清空临时手牌？')) return;
      try {
        const res = await fetch('/api/stash', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'clear' })
        });
        const data = await res.json();
        this.stashIds = data.stash || [];
        this.showToast('已清空临时手牌');
      } catch (e) {
        console.error(e);
      }
    },

    copyAllStashWikis() {
      if (!this.stashMaps.length) return;
      const wikis = this.stashMaps.map(m => `[[${m.diskName}]]`).join('\n');
      navigator.clipboard.writeText(wikis);
      this.showToast(`已批量复制今日手牌 ${this.stashMaps.length} 张地图的维基链接`);
    },

    // 变体简略名称推断
    getVariantShortName(map) {
      const name = map.diskName.toLowerCase();
      if (name.includes('night')) return '夜晚';
      if (name.includes('day')) return '白天';
      if (name.includes('rain')) return '雨天';
      if (name.includes('snow') || name.includes('winter')) return '雪天';
      if (name.includes('sunset') || name.includes('dawn')) return '黄昏';
      if (name.includes('acid') || name.includes('toxic')) return '酸蚀';
      if (map.isGrid) return 'GRID';
      return '原图';
    },

    switchRoamVariant(v) {
      this.roamMap = v;
      this.$nextTick(() => {
        this.resetRoamFit();
      });
    },

    async addSourceDirect(folderPath) {
      try {
        const res = await fetch('/api/sources', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ folderPath })
        });
        const ret = await res.json();
        if (ret.alreadyExists) {
          this.showToast(`源目录已存在: ${folderPath}`);
        } else {
          this.showToast(`成功导入源目录，索引 ${ret.count} 张地图`);
        }
        await this.reloadStore();
      } catch (e) {
        this.showToast('导入源目录失败: ' + e);
      }
    },

    async openAddSourceModal() {
      this.newSourcePath = '';
      this.showAddSourceModal = true;
    },

    async selectNativeFolderForSource() {
      try {
        const res = await fetch('/api/select-folder');
        const data = await res.json();
        if (data.folder) {
          this.newSourcePath = data.folder;
        }
      } catch (e) {
        console.error(e);
      }
    },

    async selectNativeFolderForMove() {
      try {
        const res = await fetch('/api/select-folder');
        const data = await res.json();
        if (data.folder) {
          this.batchMoveTargetDir = data.folder;
        }
      } catch (e) {
        console.error(e);
      }
    },

    async confirmAddSource() {
      if (!this.newSourcePath.trim()) return;
      const target = this.newSourcePath.trim();
      this.showAddSourceModal = false;
      await this.addSourceDirect(target);
    },

    async removeSource(id) {
      if (confirm('确认从软件索引中移除该源文件夹？（仅注销本地索引，不删除磁盘原文件）')) {
        await fetch(`/api/sources/${id}`, { method: 'DELETE' });
        this.showToast('已从索引中移除该源目录');
        await this.reloadStore();
      }
    },

    async scanMaps() {
      this.isScanning = true;
      try {
        const res = await fetch('/api/scan', { method: 'POST' });
        const data = await res.json();
        this.showToast(`扫描更新完毕：新增 ${data.added} 张，共 ${data.total} 张地图`);
        await this.reloadStore();
      } catch (e) {
        this.showToast('扫描出错: ' + e);
      } finally {
        this.isScanning = false;
      }
    },

    onSearchInput() {
      this.currentLimit = 72;
    },

    clearSearch() {
      this.searchKeyword = '';
      this.currentLimit = 72;
    },

    onViewportScroll(e) {
      const el = e.target;
      if (el.scrollHeight - (el.scrollTop + el.clientHeight) < 300) {
        if (this.hasMoreItems) {
          this.currentLimit += 48;
        }
      }
    },

    onThumbError(e, fullPath) {
      if (e.target) {
        if (!e.target.dataset.fallback) {
          e.target.dataset.fallback = '1';
          e.target.src = '/raw-image?path=' + encodeURIComponent(fullPath);
        } else {
          // 原图亦无法加载或非图像文件，隐藏破损裂图并展示暗夜战术占位
          e.target.style.opacity = '0';
          const p = e.target.parentElement;
          if (p && !p.querySelector('.broken-thumb-placeholder')) {
            const ph = document.createElement('div');
            ph.className = 'broken-thumb-placeholder';
            ph.innerHTML = '<span class="icon">⚠️</span><span>无效或缺失图像</span>';
            p.appendChild(ph);
          }
        }
      }
    },

    onTagClick(tagName, event) {
      const isCtrl = event.ctrlKey || event.metaKey;
      const idx = this.selectedTags.indexOf(tagName);

      if (isCtrl) {
        if (idx > -1) {
          this.selectedTags.splice(idx, 1);
        } else {
          this.selectedTags.push(tagName);
        }
      } else {
        if (idx > -1 && this.selectedTags.length === 1) {
          this.selectedTags = [];
        } else {
          this.selectedTags = [tagName];
        }
      }
    },

    addTagToFilter(tagName) {
      if (!this.selectedTags.includes(tagName)) {
        this.selectedTags.push(tagName);
      }
    },

    getTagColor(tagName) {
      const found = this.tags.find(t => t.name === tagName);
      return found ? found.color : '#d4af37';
    },

    onCardClick(map, event) {
      const isCtrl = event.ctrlKey || event.metaKey;
      const isShift = event.shiftKey;

      if (this.isBatchMode || isCtrl || isShift) {
        if (isShift && this.lastClickedMapId) {
          const list = this.displayedGroupItems.map(item => item.primaryMap);
          const idx1 = list.findIndex(m => m.id === this.lastClickedMapId);
          const idx2 = list.findIndex(m => m.id === map.id);
          if (idx1 > -1 && idx2 > -1) {
            const start = Math.min(idx1, idx2);
            const end = Math.max(idx1, idx2);
            for (let i = start; i <= end; i++) {
              this.selectedMapIds.add(list[i].id);
            }
            this.selectedMapIds = new Set(this.selectedMapIds);
          }
        } else {
          if (this.selectedMapIds.has(map.id)) {
            this.selectedMapIds.delete(map.id);
          } else {
            this.selectedMapIds.add(map.id);
          }
          this.selectedMapIds = new Set(this.selectedMapIds);
        }
      } else {
        this.activeMap = map;
      }
      this.lastClickedMapId = map.id;
    },

    toggleMapSelection(id) {
      if (this.selectedMapIds.has(id)) {
        this.selectedMapIds.delete(id);
      } else {
        this.selectedMapIds.add(id);
      }
      this.selectedMapIds = new Set(this.selectedMapIds);
    },

    toggleBatchMode() {
      this.isBatchMode = !this.isBatchMode;
      if (!this.isBatchMode && this.selectedMapIds.size === 0) {
        this.showToast('已退出批量模式');
      } else if (this.isBatchMode) {
        this.showToast('已激活批量模式');
      }
    },

    selectAllCurrent() {
      for (const item of this.displayedGroupItems) {
        this.selectedMapIds.add(item.primaryMap.id);
      }
      this.selectedMapIds = new Set(this.selectedMapIds);
      this.showToast(`已选中当前筛选全部 ${this.selectedMapIds.size} 项`);
    },

    clearSelection() {
      this.selectedMapIds.clear();
      this.selectedMapIds = new Set();
      this.isBatchMode = false;
    },

    onContentMouseDown(e) {
      if (e.target.closest('.map-card') || e.target.closest('.toolbar') || e.target.closest('.batch-bar') || e.target.closest('.stash-drawer')) {
        return;
      }
      const rect = this.$refs.contentArea.getBoundingClientRect();
      this.boxStartPoint = { x: e.clientX - rect.left, y: e.clientY - rect.top };
      this.boxCurrentPoint = { ...this.boxStartPoint };
      this.isBoxSelecting = true;
    },

    onWindowMouseMove(e) {
      if (this.isBoxSelecting && this.$refs.contentArea) {
        const rect = this.$refs.contentArea.getBoundingClientRect();
        this.boxCurrentPoint = { x: e.clientX - rect.left, y: e.clientY - rect.top };
      }
    },

    onWindowMouseUp() {
      if (this.isBoxSelecting) {
        this.isBoxSelecting = false;
        const selRect = this.selectionBoxRect;
        if (selRect.width > 10 && selRect.height > 10) {
          const cards = this.$refs.contentArea.querySelectorAll('.map-card');
          const parentRect = this.$refs.contentArea.getBoundingClientRect();
          let hitCount = 0;
          cards.forEach(card => {
            const cr = card.getBoundingClientRect();
            const cx = cr.left - parentRect.left;
            const cy = cr.top - parentRect.top;
            const cw = cr.width;
            const ch = cr.height;

            const overlap = !(
              cx + cw < selRect.left ||
              cx > selRect.left + selRect.width ||
              cy + ch < selRect.top ||
              cy > selRect.top + selRect.height
            );

            if (overlap) {
              const id = card.dataset.id;
              if (id) {
                this.selectedMapIds.add(id);
                hitCount++;
              }
            }
          });
          if (hitCount > 0) {
            this.selectedMapIds = new Set(this.selectedMapIds);
            this.showToast(`框选添加了 ${hitCount} 项`);
          }
        }
      }
    },

    openBatchTagModal() {
      this.batchSelectedTags = [];
      this.batchTagAction = 'add';
      this.showBatchTagModal = true;
    },

    toggleBatchTagSelect(name) {
      const idx = this.batchSelectedTags.indexOf(name);
      if (idx > -1) {
        this.batchSelectedTags.splice(idx, 1);
      } else {
        this.batchSelectedTags.push(name);
      }
    },

    addCustomTagToBatch() {
      if (!this.batchCustomTagInput.trim()) return;
      const t = this.batchCustomTagInput.trim().replace(/^#+/, '');
      if (!this.batchSelectedTags.includes(t)) {
        this.batchSelectedTags.push(t);
      }
      this.batchCustomTagInput = '';
    },

    async applyBatchTags() {
      const mapIds = Array.from(this.selectedMapIds);
      if (!mapIds.length || !this.batchSelectedTags.length) return;

      try {
        const res = await fetch('/api/maps/batch-tags', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            mapIds,
            action: this.batchTagAction,
            tags: this.batchSelectedTags
          })
        });
        const data = await res.json();
        if (data.tags) {
          this.tags = data.tags;
        }
        this.showToast(`成功批量操作 ${mapIds.length} 张地图的标签并持久化记录！`);
        this.showBatchTagModal = false;
        await this.reloadStore();
      } catch (e) {
        this.showToast('批量打标失败: ' + e);
      }
    },

    openBatchMoveModal() {
      this.moveTargetMapIds = Array.from(this.selectedMapIds);
      this.batchMoveTargetDir = '';
      this.showBatchMoveModal = true;
    },

    singlePhysicalMove(map) {
      this.moveTargetMapIds = [map.id];
      this.batchMoveTargetDir = '';
      this.showBatchMoveModal = true;
    },

    async confirmPhysicalMove() {
      if (!this.batchMoveTargetDir.trim() || !this.moveTargetMapIds.length) return;
      const targetDir = this.batchMoveTargetDir.trim();

      try {
        const res = await fetch('/api/maps/batch-move', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            mapIds: this.moveTargetMapIds,
            targetDir
          })
        });
        const ret = await res.json();
        if (ret.success) {
          this.showToast(`已将 ${ret.movedCount} 张地图移动至 ${targetDir}`);
          this.showBatchMoveModal = false;
          this.clearSelection();
          await this.reloadStore();
          if (this.activeMap) {
            this.activeMap = this.maps[this.activeMap.id] || null;
          }
        } else {
          this.showToast('移动失败: ' + (ret.message || '未知错误'));
        }
      } catch (e) {
        this.showToast('文件移动异常: ' + e);
      }
    },

    // ==================== 拖拽投放操作 ====================
    onCardDragStart(map, event) {
      const primaryId = event.currentTarget?.dataset?.id;
      let ids = [map.id];
      if (this.selectedMapIds.size > 0 && (this.selectedMapIds.has(map.id) || (primaryId && this.selectedMapIds.has(primaryId)))) {
        ids = Array.from(this.selectedMapIds);
      }
      this.draggingMapIds = ids;

      if (event.dataTransfer) {
        event.dataTransfer.effectAllowed = 'move';
        event.dataTransfer.setData('text/plain', JSON.stringify(ids));

        // 自定义多图拖拽数量提示浮标
        if (ids.length > 1) {
          const badge = document.createElement('div');
          badge.className = 'drag-ghost-badge';
          badge.textContent = `📦 正在拖动 ${ids.length} 张地图`;
          badge.style.cssText = 'position:fixed;top:-1000px;left:-1000px;padding:8px 14px;background:#d4af37;color:#141414;font-weight:700;font-size:13px;border-radius: 0;box-shadow:0 4px 12px rgba(0,0,0,0.4);z-index:99999;pointer-events:none;';
          document.body.appendChild(badge);
          event.dataTransfer.setDragImage(badge, 20, 20);
          setTimeout(() => {
            if (badge.parentNode) badge.parentNode.removeChild(badge);
          }, 0);
        }
      }
    },

    onCardDragEnd() {
      this.draggingMapIds = [];
      this.dragOverTarget = { type: null, id: null };
    },

    onDragOverTarget(type, id, event) {
      if (!this.draggingMapIds.length) return;
      if (event.dataTransfer) {
        event.dataTransfer.dropEffect = 'move';
      }
      if (this.dragOverTarget.type !== type || this.dragOverTarget.id !== id) {
        this.dragOverTarget = { type, id };
      }
    },

    onDragLeaveTarget(type, id) {
      if (this.dragOverTarget.type === type && this.dragOverTarget.id === id) {
        this.dragOverTarget = { type: null, id: null };
      }
    },

    async onDropToTag(tagName) {
      const ids = [...this.draggingMapIds];
      this.onCardDragEnd();
      if (!ids.length) return;

      try {
        const res = await fetch('/api/maps/batch-tags', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            mapIds: ids,
            action: 'add',
            tags: [tagName]
          })
        });
        const data = await res.json();
        if (data.tags) {
          this.tags = data.tags;
        }
        await this.reloadStore();
        if (this.activeMap) {
          this.activeMap = this.maps[this.activeMap.id] || null;
        }
        this.showToast(`已为 ${ids.length} 张地图添加标签 #${tagName}`);
      } catch (e) {
        this.showToast('拖拽打标失败: ' + e);
      }
    },

    async onDropToSource(src) {
      const ids = [...this.draggingMapIds];
      this.onCardDragEnd();
      if (!ids.length || !src?.path) return;

      const normTarget = src.path.replace(/[\\/]+$/, '').toLowerCase();
      const movableIds = ids.filter(id => {
        const m = this.maps[id];
        if (!m?.fullPath) return false;
        const parentDir = m.fullPath.replace(/[\\/][^\\/]+$/, '').toLowerCase();
        return parentDir !== normTarget;
      });
      if (!movableIds.length) {
        this.showToast(`选中的地图已位于 "${src.name}" 目录下`);
        return;
      }

      if (!confirm(`确认将 ${movableIds.length} 张地图移动到文件夹 "${src.name}" (${src.path}) 吗？`)) {
        return;
      }

      try {
        const res = await fetch('/api/maps/batch-move', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            mapIds: movableIds,
            targetDir: src.path
          })
        });
        const ret = await res.json();
        if (ret.success) {
          this.showToast(`已将 ${ret.movedCount} 张地图移动至目录 "${src.name}"`);
          this.clearSelection();
          await this.reloadStore();
          if (this.activeMap) {
            this.activeMap = this.maps[this.activeMap.id] || null;
          }
        } else {
          this.showToast('移动失败: ' + (ret.message || '未知错误'));
        }
      } catch (e) {
        this.showToast('拖拽移动失败: ' + e);
      }
    },

    async onDropToFavorite() {
      const ids = [...this.draggingMapIds];
      this.onCardDragEnd();
      if (!ids.length) return;

      try {
        const res = await fetch('/api/favorites', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mapIds: ids, action: 'add' })
        });
        const data = await res.json();
        this.favoriteIds = data.favorites || [];
        this.showToast(`已将 ${ids.length} 张地图加入我的收藏`);
      } catch (e) {
        this.showToast('加入收藏失败: ' + e);
      }
    },

    async onDropToStash() {
      const ids = [...this.draggingMapIds];
      this.onCardDragEnd();
      if (!ids.length) return;

      try {
        const res = await fetch('/api/stash', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mapIds: ids, action: 'add' })
        });
        const data = await res.json();
        this.stashIds = data.stash || [];
        this.showToast(`已将 ${ids.length} 张地图加入临时手牌`);
      } catch (e) {
        this.showToast('加入手牌失败: ' + e);
      }
    },

    // ==================== 地图删除功能 ====================
    openBatchDeleteModal() {
      const ids = Array.from(this.selectedMapIds);
      if (!ids.length) return;
      this.deleteTargetMapIds = ids;
      this.showDeleteModal = true;
    },

    singleDeleteMap(map) {
      if (!map) return;
      this.deleteTargetMapIds = [map.id];
      this.showDeleteModal = true;
    },

    async batchRemoveFavorites() {
      const ids = Array.from(this.selectedMapIds);
      if (!ids.length) return;
      try {
        const res = await fetch('/api/favorites', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mapIds: ids, action: 'remove' })
        });
        const data = await res.json();
        this.favoriteIds = data.favorites || [];
        this.showToast(`已将 ${ids.length} 张地图移出收藏`);
        this.clearSelection();
      } catch (e) {
        this.showToast('移出收藏失败: ' + e);
      }
    },

    async executeDeleteMaps(mode) {
      if (!this.deleteTargetMapIds.length) return;
      const ids = [...this.deleteTargetMapIds];

      if (mode === 'recycle') {
        if (!confirm(`确认将这 ${ids.length} 张地图的原文件移至系统回收站并清除索引吗？`)) {
          return;
        }
      }

      try {
        const res = await fetch('/api/maps/batch-delete', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mapIds: ids, mode })
        });
        const ret = await res.json();
        this.showDeleteModal = false;

        if (mode === 'favorite_remove') {
          this.favoriteIds = ret.favorites || [];
          this.showToast(`已将 ${ret.removedCount} 张地图移出收藏`);
        } else if (mode === 'index') {
          this.showToast(`已从软件索引中移除 ${ret.deletedCount} 张地图（原文件已保留）`);
          this.clearSelection();
          if (this.activeMap && ids.includes(this.activeMap.id)) {
            this.activeMap = null;
          }
          await this.reloadStore();
        } else if (mode === 'recycle') {
          const msg = ret.failedCount > 0
            ? `已移入回收站 ${ret.deletedCount} 张，失败 ${ret.failedCount} 张`
            : `已将 ${ret.deletedCount} 张地图移入系统回收站`;
          this.showToast(msg);
          this.clearSelection();
          if (this.activeMap && ids.includes(this.activeMap.id)) {
            this.activeMap = null;
          }
          await this.reloadStore();
        }
      } catch (e) {
        this.showToast('删除操作失败: ' + e);
      }
    },

    // ==================== 右键快捷菜单与数据备份 ====================
    openCardContextMenu(item, event) {
      const map = item.activeVariant || item.primaryMap;
      const inBatch = this.selectedMapIds.size > 1 && (this.selectedMapIds.has(map.id) || this.selectedMapIds.has(item.primaryMap.id));
      const menuW = 200;
      const menuH = inBatch ? 160 : 260;
      const x = Math.min(event.clientX, window.innerWidth - menuW - 12);
      const y = Math.min(event.clientY, window.innerHeight - menuH - 12);
      this.contextMenu = {
        visible: true,
        x: Math.max(8, x),
        y: Math.max(8, y),
        map,
        batchCount: inBatch ? this.selectedMapIds.size : 1
      };
    },

    closeContextMenu() {
      if (this.contextMenu.visible) {
        this.contextMenu.visible = false;
      }
    },

    runContextAction(action) {
      const map = this.contextMenu.map;
      const isBatch = this.contextMenu.batchCount > 1;
      this.closeContextMenu();
      if (!map) return;

      if (action === 'roam') {
        this.openCanvasRoam(map);
      } else if (action === 'favorite') {
        this.toggleFavorite(map.id);
      } else if (action === 'stash') {
        if (isBatch) {
          this.batchAddToStash();
        } else {
          this.toggleStash(map.id);
        }
      } else if (action === 'wiki') {
        this.copyAtlasWiki(map);
      } else if (action === 'explorer') {
        this.openInExplorer(map);
      } else if (action === 'move') {
        if (isBatch) {
          this.openBatchMoveModal();
        } else {
          this.singlePhysicalMove(map);
        }
      } else if (action === 'delete') {
        if (isBatch) {
          this.openBatchDeleteModal();
        } else {
          this.singleDeleteMap(map);
        }
      }
    },

    async exportBackupJson() {
      try {
        const res = await fetch('/api/backup/export');
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        const dateStr = new Date().toISOString().slice(0, 10);
        a.href = url;
        a.download = `mapdeck_backup_${dateStr}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        this.showToast('索引备份文件已导出');
      } catch (e) {
        this.showToast('导出备份失败: ' + e);
      }
    },

    async importBackupJson(event) {
      const file = event.target.files?.[0];
      event.target.value = '';
      if (!file) return;
      if (!confirm(`确认从 "${file.name}" 恢复索引备份吗？这将覆盖当前的标签、别名与收藏配置。`)) {
        return;
      }
      try {
        const text = await file.text();
        const parsed = JSON.parse(text);
        const res = await fetch('/api/backup/import', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(parsed)
        });
        const ret = await res.json();
        if (ret.success) {
          await this.reloadStore();
          this.showToast(`已恢复备份：${ret.mapsCount} 张地图索引，${ret.tagsCount} 个标签`);
        } else {
          this.showToast(ret.message || '导入失败：无效的备份格式');
        }
      } catch (e) {
        this.showToast('导入备份失败: ' + e);
      }
    },

    async saveAlias() {
      if (!this.activeMap) return;
      await fetch(`/api/maps/${this.activeMap.id}/alias`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ alias: this.activeMap.alias })
      });
      this.showToast('别名已保存至本地索引');
    },

    async submitCustomTag() {
      if (!this.activeMap || !this.customTagInput.trim()) return;
      const t = this.customTagInput.trim().replace(/^#+/, '');
      if (!t) return;
      await this.addTagToMapDirect(t);
      this.customTagInput = '';
    },

    async addTagToMapDirect(tagName) {
      if (!this.activeMap || !tagName) return;
      const cleanTag = tagName.trim().replace(/^#+/, '');
      if (!cleanTag) return;
      if (!this.activeMap.tags) this.activeMap.tags = [];
      if (!this.activeMap.tags.includes(cleanTag)) {
        this.activeMap.tags.push(cleanTag);
        try {
          const res = await fetch(`/api/maps/${this.activeMap.id}/tags`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tags: this.activeMap.tags })
          });
          const data = await res.json();
          if (data && data.tags) {
            this.tags = data.tags;
          }
          this.showToast(`已为当前地图添加 #${cleanTag} 并记录到标签库`);
        } catch (e) {
          this.showToast(`添加标签失败: ${e}`);
        }
      }
    },

    async removeTagFromMap(tagName) {
      if (!this.activeMap || !this.activeMap.tags) return;
      this.activeMap.tags = this.activeMap.tags.filter(t => t !== tagName);
      try {
        const res = await fetch(`/api/maps/${this.activeMap.id}/tags`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ tags: this.activeMap.tags })
        });
        const data = await res.json();
        if (data && data.tags) {
          this.tags = data.tags;
        }
        this.showToast(`已移除 #${tagName} 标签`);
      } catch (e) {
        this.showToast(`移除标签失败: ${e}`);
      }
    },

    copyAtlasWiki(map) {
      if (!map) return;
      const wiki = `[[${map.diskName}]]`;
      navigator.clipboard.writeText(wiki).then(() => {
        this.showToast(`已复制 Atlas 维基链接：${wiki}`);
      });
    },

    async openInExplorer(map) {
      if (!map) return;
      await fetch('/api/open-explorer', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filePath: map.fullPath })
      });
      this.showToast('正在打开 Windows 资源管理器并高亮选中原图...');
    },

    openCreateTagModal() {
      this.editingTag = null;
      this.tagForm = { name: '', color: '#d4af37' };
      this.showTagModal = true;
    },

    openEditTagModal(tag) {
      this.editingTag = tag;
      this.tagForm = { name: tag.name, color: tag.color };
      this.showTagModal = true;
    },

    async saveTagForm() {
      if (!this.tagForm.name.trim()) return;
      if (this.editingTag) {
        await fetch('/api/tags', {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            id: this.editingTag.id,
            name: this.tagForm.name.trim(),
            color: this.tagForm.color
          })
        });
        this.showToast('标签属性已更新');
      } else {
        await fetch('/api/tags', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: this.tagForm.name.trim(),
            color: this.tagForm.color
          })
        });
        this.showToast(`新标签 #${this.tagForm.name} 创建成功`);
      }
      this.showTagModal = false;
      await this.reloadStore();
    },

    async deleteCurrentTag() {
      if (!this.editingTag) return;
      if (confirm(`确认删除标签 #${this.editingTag.name}？（将从所有地图中解绑）`)) {
        await fetch(`/api/tags/${this.editingTag.id}`, { method: 'DELETE' });
        this.showToast('标签已删除并从全部地图中解绑');
        this.showTagModal = false;
        await this.reloadStore();
      }
    },

    // ==================== 内置缩放漫游画布 ====================
    openCanvasRoam(map) {
      this.roamMap = map;
      this.roamScale = 1;
      this.roamTranslate = { x: 0, y: 0 };
      this.roamImageNatural = { width: 0, height: 0 };
      this.$nextTick(() => {
        this.resetRoamFit();
      });
    },

    closeCanvasRoam() {
      this.roamMap = null;
      this.isRoamDragging = false;
    },

    onRoamImageLoad(e) {
      const img = e.target;
      this.roamImageNatural = {
        width: img.naturalWidth || 0,
        height: img.naturalHeight || 0
      };
      this.resetRoamFit();
    },

    resetRoamFit() {
      if (!this.$refs.roamViewport || !this.roamImageNatural.width) return;
      const vp = this.$refs.roamViewport;
      const vw = vp.clientWidth;
      const vh = vp.clientHeight;
      const iw = this.roamImageNatural.width;
      const ih = this.roamImageNatural.height;

      const scaleX = (vw - 40) / iw;
      const scaleY = (vh - 40) / ih;
      this.roamScale = Math.min(scaleX, scaleY, 1);

      const renderedW = iw * this.roamScale;
      const renderedH = ih * this.roamScale;
      this.roamTranslate = {
        x: (vw - renderedW) / 2,
        y: (vh - renderedH) / 2
      };
    },

    resetRoam100() {
      if (!this.$refs.roamViewport || !this.roamImageNatural.width) return;
      const vp = this.$refs.roamViewport;
      const vw = vp.clientWidth;
      const vh = vp.clientHeight;
      const iw = this.roamImageNatural.width;
      const ih = this.roamImageNatural.height;

      this.roamScale = 1;
      this.roamTranslate = {
        x: (vw - iw) / 2,
        y: (vh - ih) / 2
      };
    },

    toggleRoamFit100() {
      if (Math.abs(this.roamScale - 1) < 0.1) {
        this.resetRoamFit();
      } else {
        this.resetRoam100();
      }
    },

    zoomIn() {
      this.applyZoom(1.25);
    },

    zoomOut() {
      this.applyZoom(0.8);
    },

    applyZoom(factor, clientOriginX = null, clientOriginY = null) {
      const vp = this.$refs.roamViewport;
      if (!vp) return;
      const vpRect = vp.getBoundingClientRect();
      const ox = clientOriginX !== null ? clientOriginX - vpRect.left : vp.clientWidth / 2;
      const oy = clientOriginY !== null ? clientOriginY - vpRect.top : vp.clientHeight / 2;

      const newScale = Math.max(0.05, Math.min(25, this.roamScale * factor));
      const actualRatio = newScale / this.roamScale;

      this.roamTranslate = {
        x: ox - (ox - this.roamTranslate.x) * actualRatio,
        y: oy - (oy - this.roamTranslate.y) * actualRatio
      };
      this.roamScale = newScale;
    },

    onRoamWheel(e) {
      const factor = e.deltaY < 0 ? 1.15 : 0.87;
      this.applyZoom(factor, e.clientX, e.clientY);
    },

    onRoamMouseDown(e) {
      if (e.target.closest('.roam-top-bar') || e.target.closest('.roam-bottom-bar')) return;
      this.isRoamDragging = true;
      this.roamDragStart = {
        x: e.clientX - this.roamTranslate.x,
        y: e.clientY - this.roamTranslate.y
      };
    },

    onRoamMouseMove(e) {
      if (this.isRoamDragging) {
        this.roamTranslate = {
          x: e.clientX - this.roamDragStart.x,
          y: e.clientY - this.roamDragStart.y
        };
      }
    },

    onRoamMouseUp() {
      this.isRoamDragging = false;
    },

    prevRoamMap() {
      const idx = this.currentRoamIndex;
      if (idx > 0) {
        this.openCanvasRoam(this.rawFilteredMaps[idx - 1]);
      }
    },

    nextRoamMap() {
      const idx = this.currentRoamIndex;
      if (idx > -1 && idx < this.rawFilteredMaps.length - 1) {
        this.openCanvasRoam(this.rawFilteredMaps[idx + 1]);
      }
    },

    // 极致键盘流处理
    handleKeyDown(e) {
      const isInput = ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName);

      if (e.key === '/' && !isInput && !this.roamMap) {
        e.preventDefault();
        this.$refs.searchInput?.focus();
        return;
      }

      if (isInput) {
        if (e.key === 'Escape') {
          e.target.blur();
        }
        return;
      }

      if (this.roamMap) {
        if (e.key === 'Escape' || e.code === 'Space') {
          e.preventDefault();
          this.closeCanvasRoam();
        } else if (e.key === 'ArrowLeft') {
          e.preventDefault();
          this.prevRoamMap();
        } else if (e.key === 'ArrowRight') {
          e.preventDefault();
          this.nextRoamMap();
        } else if (e.key === '0') {
          this.resetRoamFit();
        } else if (e.key === '1') {
          this.resetRoam100();
        } else if (e.key === '=' || e.key === '+') {
          this.zoomIn();
        } else if (e.key === '-') {
          this.zoomOut();
        } else if (e.key === 'f' || e.key === 'F') {
          this.toggleFavorite(this.roamMap.id);
        } else if (e.key === 't' || e.key === 'T') {
          this.toggleStash(this.roamMap.id);
        }
      } else {
        if (e.code === 'Space' && this.activeMap) {
          e.preventDefault();
          this.openCanvasRoam(this.activeMap);
        } else if (e.key === 'Escape') {
          if (this.contextMenu.visible) {
            this.closeContextMenu();
          } else if (this.showDeleteModal) {
            this.showDeleteModal = false;
          } else if (this.showBatchMoveModal) {
            this.showBatchMoveModal = false;
          } else if (this.showBatchTagModal) {
            this.showBatchTagModal = false;
          } else if (this.showTagModal) {
            this.showTagModal = false;
          } else if (this.showAddSourceModal) {
            this.showAddSourceModal = false;
          } else if (this.showSettingsModal) {
            this.showSettingsModal = false;
          } else if (this.showGuideModal) {
            this.showGuideModal = false;
          } else if (this.showStashDrawer) {
            this.showStashDrawer = false;
          } else if (this.selectedMapIds.size > 0) {
            this.clearSelection();
          } else if (this.activeMap) {
            this.activeMap = null;
          }
        } else if ((e.key === 'f' || e.key === 'F') && this.activeMap) {
          this.toggleFavorite(this.activeMap.id);
        } else if ((e.key === 't' || e.key === 'T') && this.activeMap) {
          this.toggleStash(this.activeMap.id);
        } else if (e.key === 'Delete' && !this.showDeleteModal && !this.showBatchMoveModal && !this.showBatchTagModal && !this.showAddSourceModal && !this.showTagModal && !this.showSettingsModal) {
          if (this.selectedMapIds.size > 0) {
            e.preventDefault();
            this.openBatchDeleteModal();
          } else if (this.activeMap) {
            e.preventDefault();
            this.singleDeleteMap(this.activeMap);
          }
        } else if (e.key === 'j' || e.key === 'J' || e.key === 'ArrowDown') {
          // 下一个卡片焦点
          this.moveFocusCard(1);
        } else if (e.key === 'k' || e.key === 'K' || e.key === 'ArrowUp') {
          // 上一个卡片焦点
          this.moveFocusCard(-1);
        }
      }
    },

    moveFocusCard(delta) {
      const list = this.displayedGroupItems.map(i => i.primaryMap);
      if (!list.length) return;
      let curIdx = this.activeMap ? list.findIndex(m => m.id === this.activeMap.id) : -1;
      let nextIdx = curIdx + delta;
      if (nextIdx < 0) nextIdx = 0;
      if (nextIdx >= list.length) nextIdx = list.length - 1;
      this.activeMap = list[nextIdx];
    },

    async toggleStructuredTag(category, tagName) {
      if (!this.activeMap) return;
      if (!this.activeMap.tags) this.activeMap.tags = [];
      let tags = [...this.activeMap.tags];

      let isMulti = false;
      let groupList = [];
      if (category === 'grid') {
        isMulti = !!this.settings.multiGridTag;
        groupList = ['有网格', '无网格'];
      } else if (category === 'time') {
        isMulti = !!this.settings.multiTimeTag;
        groupList = ['黎明', '白天', '正午', '黄昏', '黑夜'];
      } else if (category === 'weather') {
        isMulti = !!this.settings.multiWeatherTag;
        groupList = ['晴', '阴', '云', '雨', '雪', '风'];
      }

      const has = tags.includes(tagName);
      if (isMulti) {
        if (has) {
          tags = tags.filter(t => t !== tagName);
        } else {
          tags.push(tagName);
        }
      } else {
        // 单选互斥：先清除同组，如果原本未勾选则加入当前标签
        tags = tags.filter(t => !groupList.includes(t));
        if (!has) {
          tags.push(tagName);
        }
      }

      // 同步底层的 isGrid 属性
      let isGrid = this.activeMap.isGrid;
      if (tags.includes('有网格')) isGrid = true;
      else if (tags.includes('无网格')) isGrid = false;

      this.activeMap.isGrid = isGrid;
      this.activeMap.tags = tags;

      try {
        const res = await fetch(`/api/maps/${this.activeMap.id}/tags`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ tags, isGrid })
        });
        const data = await res.json();
        if (data && data.tags) {
          this.tags = data.tags;
        }
      } catch (e) {
        this.showToast('更新标签失败: ' + e);
      }
    },

    hasStructuredTag(tagName) {
      if (!this.activeMap || !this.activeMap.tags) return false;
      return this.activeMap.tags.includes(tagName);
    },

    async updateSettings(patch) {
      this.settings = { ...this.settings, ...patch };
      if (patch.cardSize !== undefined) {
        this.cardMinSize = patch.cardSize;
      }
      try {
        await fetch('/api/settings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(this.settings)
        });
      } catch (e) {
        console.error('Save settings error:', e);
      }
    },

    async openExternalUrl(url) {
      try {
        await fetch('/api/open-url', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url })
        });
      } catch (e) {
        window.open(url, '_blank');
      }
    },

    copyText(text, successTip = '已复制到剪贴板') {
      navigator.clipboard.writeText(text).then(() => {
        this.showToast(successTip);
      });
    },

    formatFileSize(bytes) {
      if (!bytes) return '';
      if (bytes < 1024) return bytes + ' B';
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
      return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    }
  }
};
</script>

<style scoped>
/* ==================== 基础结构与暗夜炭黑底色 ==================== */
.app-container {
  display: flex;
  flex-direction: column;
  width: 100vw;
  height: 100vh;
  background-color: #141414;
  color: #ededed;
  font-family: 'FusionPixel', "Microsoft YaHei", "PingFang SC", monospace;
  user-select: none;
  overflow: hidden;
}

/* 顶栏 */
.title-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  background-color: #1a1a1a;
  border-bottom: 1px solid #282828;
  padding: 0 20px;
  gap: 20px;
  flex-shrink: 0;
}

.brand { display: flex; align-items: center; gap: 10px; }
.brand-icon { font-size: 24px; }
.brand-titles { display: flex; flex-direction: column; }
.brand-name {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 0.5px;
  color: #d4af37;
}
.brand-sub { font-size: 10px; color: #888; letter-spacing: 0.2px; }
.badge-version {
  font-size: 11px;
  background: #252525;
  color: #e5c07b;
  border: 1px solid #3d351b;
  padding: 2px 7px;
  border-radius: 0;
  font-weight: 600;
}

/* 搜索框 */
.search-box {
  display: flex;
  align-items: center;
  background: #111111;
  border: 1px solid #333333;
  border-radius: 0;
  padding: 7px 14px;
  width: 480px;
  transition: all 0.2s;
  position: relative;
}
.search-box:focus-within {
  border-color: #d4af37;
  box-shadow: 0 0 8px rgba(212, 175, 55, 0.25);
}
.search-icon { color: #888; font-size: 14px; }
.search-box input {
  background: transparent;
  border: none;
  outline: none;
  color: #ededed;
  width: 100%;
  margin-left: 10px;
  font-size: 13px;
}
.clear-btn { color: #666; cursor: pointer; padding: 0 4px; font-size: 13px; }
.clear-btn:hover { color: #d4af37; }
.kbd-hint {
  font-size: 11px;
  background: #222;
  border: 1px solid #3a3a3a;
  color: #888;
  padding: 1px 6px;
  border-radius: 0;
}

.top-actions { display: flex; align-items: center; gap: 12px; }

/* 临时手牌切换按钮 */
.btn-stash-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #202020;
  border: 1px solid #383838;
  color: #ccc;
  padding: 6px 12px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
  transition: all 0.15s;
}
.btn-stash-toggle:hover { border-color: #d4af37; color: #d4af37; }
.btn-stash-toggle.active {
  background: #2f2715;
  border-color: #d4af37;
  color: #e5c07b;
}
.stash-count-badge {
  font-size: 10px;
  background: #d4af37;
  color: #141414;
  padding: 1px 6px;
  border-radius: 0;
  font-weight: 700;
}

.btn-primary-action {
  display: flex;
  align-items: center;
  gap: 6px;
  background: linear-gradient(180deg, #3a311b 0%, #262012 100%);
  border: 1px solid #d4af37;
  color: #e5c07b;
  padding: 7px 16px;
  border-radius: 0;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.15s;
}
.btn-primary-action:hover {
  background: #d4af37;
  color: #141414;
  box-shadow: 0 0 12px rgba(212, 175, 55, 0.35);
}

/* 主体区域 */
.main-body {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
  position: relative;
}

/* 左侧边栏 */
.sidebar {
  width: 280px;
  background-color: #181818;
  border-right: 1px solid #262626;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 18px;
  overflow-y: auto;
  flex-shrink: 0;
}
.sidebar-section { display: flex; flex-direction: column; gap: 8px; }
.section-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  font-weight: 700;
  color: #888;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.title-with-logic { display: flex; align-items: center; gap: 8px; }
.btn-text-action {
  background: none;
  border: none;
  color: #d4af37;
  cursor: pointer;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 4px;
}
.btn-text-action:hover { text-decoration: underline; color: #fff; }

/* 快捷核心视图 */
.quick-views { display: flex; flex-direction: column; gap: 4px; }
.quick-view-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  border-radius: 0;
  background: #202020;
  border: 1px solid transparent;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.15s;
}
.quick-view-item:hover { background: #262626; }
.quick-view-item.active {
  background: #2f2715;
  border-color: #d4af37;
  color: #e5c07b;
  font-weight: 600;
}
.count-badge {
  font-size: 11px;
  background: #2d2d2d;
  color: #bbb;
  padding: 1px 6px;
  border-radius: 0;
}
.count-badge.gold { background: #3d341d; color: #d4af37; font-weight: 700; }
.count-badge.accent { background: #283726; color: #98c379; font-weight: 700; }
.quick-view-item.active .count-badge { background: #d4af37; color: #141414; }

.source-list { display: flex; flex-direction: column; gap: 4px; }
.source-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 7px 10px;
  border-radius: 0;
  background: #202020;
  border: 1px solid transparent;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.15s;
}
.source-item:hover { background: #262626; }
.source-item.active {
  background: #2f2715;
  border-color: #d4af37;
  color: #e5c07b;
}
.src-info {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow: hidden;
  white-space: nowrap;
}
.src-name { overflow: hidden; text-overflow: ellipsis; }
.remove-src { color: #666; font-size: 12px; padding: 2px 4px; }
.remove-src:hover { color: #e06c75; background: #322; }

/* 分面药丸过滤按钮 */
.filter-pills { display: flex; gap: 5px; }
.filter-pills-wrap { flex-wrap: wrap; }
.pill-btn {
  flex: 1;
  background: #222222;
  border: 1px solid #333333;
  color: #aaa;
  padding: 5px 6px;
  border-radius: 0;
  cursor: pointer;
  font-size: 11px;
  font-weight: 600;
  transition: all 0.15s;
  white-space: nowrap;
  text-align: center;
}
.pill-sm { flex: 0 0 calc(50% - 3px); }
.pill-btn:hover { background: #2c2c2c; color: #fff; }
.pill-btn.active {
  background: #332914;
  border-color: #d4af37;
  color: #d4af37;
  box-shadow: 0 0 8px rgba(212, 175, 55, 0.2);
}

/* 标签系统与 AND/OR 逻辑切换 */
.logic-switch {
  display: flex;
  background: #111;
  border: 1px solid #333;
  border-radius: 0;
  overflow: hidden;
}
.logic-btn {
  font-size: 10px;
  font-weight: 700;
  padding: 1px 6px;
  color: #777;
  cursor: pointer;
}
.logic-btn.active {
  background: #d4af37;
  color: #141414;
}
.tag-meta-tip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: #777;
}
.tag-meta-tip kbd {
  background: #252525;
  border: 1px solid #444;
  padding: 1px 4px;
  border-radius: 0;
  color: #bbb;
}
.btn-clear-tags {
  background: none;
  border: none;
  color: #e06c75;
  cursor: pointer;
  font-size: 11px;
}
.btn-clear-tags:hover { text-decoration: underline; }

.tag-capsules { display: flex; flex-wrap: wrap; gap: 6px; }
.tag-capsule {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 9px;
  border-radius: 0;
  border: 1px solid;
  background: transparent;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s;
}
.tag-capsule:hover {
  filter: brightness(1.2);
  transform: translateY(-1px);
}
.tag-capsule.selected {
  font-weight: 700;
  box-shadow: 0 0 10px rgba(212, 175, 55, 0.35);
}
.tag-hash { opacity: 0.7; }
.tag-count { font-size: 9px; opacity: 0.85; margin-left: 2px; }
.tag-palette-icon { font-size: 10px; opacity: 0.6; margin-left: 3px; }
.tag-palette-icon:hover { opacity: 1; transform: scale(1.1); }

/* ==================== 中间内容区与瀑布流 ==================== */
.content-area {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
  background-color: #141414;
}

.toolbar {
  height: 48px;
  padding: 0 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #262626;
  background-color: #181818;
  font-size: 13px;
  color: #888;
  flex-shrink: 0;
  gap: 12px;
}
.toolbar-left strong { color: #d4af37; }
.view-tag-badge {
  font-size: 10px;
  padding: 2px 7px;
  border-radius: 0;
  margin-left: 8px;
  font-weight: 700;
}
.view-tag-badge.gold { background: #3d341d; color: #d4af37; border: 1px solid #554418; }
.view-tag-badge.accent { background: #283726; color: #98c379; border: 1px solid #3c5438; }

.toolbar-right { display: flex; align-items: center; gap: 10px; }

/* 变体堆叠开关 */
.toggle-dot {
  width: 7px;
  height: 7px;
  border-radius: 0;
  background: #555;
  display: inline-block;
  margin-left: 4px;
}
.toggle-dot.on { background: #d4af37; box-shadow: 0 0 6px #d4af37; }

/* 缩略图模式切换 */
.fit-mode-toggle {
  display: flex;
  background: #111;
  border: 1px solid #333;
  border-radius: 0;
  overflow: hidden;
}
.btn-fit-toggle {
  background: none;
  border: none;
  color: #888;
  padding: 4px 8px;
  font-size: 11px;
  cursor: pointer;
  font-weight: 600;
  transition: all 0.15s;
}
.btn-fit-toggle:hover { color: #eee; }
.btn-fit-toggle.active {
  background: #332914;
  color: #d4af37;
  font-weight: 700;
}

/* 排序下拉 */
.sort-selector-wrap {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #888;
}
.sort-select {
  background: #202020;
  border: 1px solid #333;
  color: #ccc;
  padding: 3px 6px;
  border-radius: 0;
  font-size: 12px;
  outline: none;
}
.sort-select:focus { border-color: #d4af37; }

/* 尺寸调节 */
.size-slider-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #888;
}
.size-slider-wrap input[type=range] {
  width: 75px;
  accent-color: #d4af37;
  cursor: pointer;
}
.slider-value { font-size: 11px; color: #aaa; width: 34px; }

.btn-tool {
  display: flex;
  align-items: center;
  gap: 5px;
  background: #202020;
  border: 1px solid #333;
  color: #ccc;
  padding: 5px 10px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.15s;
}
.btn-tool:hover { border-color: #d4af37; color: #d4af37; }
.btn-tool.active {
  background: #332914;
  border-color: #d4af37;
  color: #d4af37;
}
.spin-icon { display: inline-block; animation: spin 1s linear infinite; }
@keyframes spin { 100% { transform: rotate(360deg); } }

/* 瀑布流容器 - 严格健康行高 */
.grid-viewport {
  flex: 1;
  min-height: 0;
  padding: 20px;
  overflow-y: scroll;
  overflow-x: hidden;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(var(--card-min-size, 240px), 1fr));
  grid-auto-rows: max-content;
  gap: 16px;
  align-content: start;
  align-items: start;
}

/* 卡片实体：确保拥有充足最小高度 */
.map-card {
  position: relative;
  background: #1c1c1c;
  border: 1px solid #282828;
  border-radius: 0;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
  display: flex;
  flex-direction: column;
  min-height: 250px;
  height: auto;
  box-sizing: border-box;
  user-select: none;
}
.map-card:hover {
  transform: translateY(-3px);
  border-color: #554418;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.7);
}
.map-card.active {
  border-color: #d4af37;
  box-shadow: 0 0 12px rgba(212, 175, 55, 0.4);
}
.map-card.selected {
  border-color: #e5c07b;
  box-shadow: 0 0 10px rgba(229, 192, 123, 0.35);
  background: #242018;
}
.map-card.is-stack {
  border-top: 2px solid #554418;
}

/* 勾选框徽标 */
.selection-checkbox {
  position: absolute;
  top: 8px;
  left: 8px;
  width: 22px;
  height: 22px;
  border-radius: 0;
  background: rgba(0, 0, 0, 0.75);
  border: 1px solid rgba(255, 255, 255, 0.4);
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #141414;
  font-size: 13px;
  font-weight: 700;
  transition: all 0.15s;
}
.selection-checkbox:hover { border-color: #d4af37; background: rgba(0, 0, 0, 0.95); }
.selection-checkbox.checked { background: #d4af37; border-color: #d4af37; }

/* 快速收藏与手牌按钮 */
.quick-stash-btn, .quick-star-btn {
  position: absolute;
  top: 8px;
  width: 24px;
  height: 24px;
  border-radius: 0;
  background: rgba(0, 0, 0, 0.75);
  border: 1px solid rgba(255, 255, 255, 0.25);
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #aaa;
  font-size: 12px;
  transition: all 0.15s;
}
.quick-stash-btn { left: 34px; }
.quick-star-btn { left: 62px; font-size: 14px; }
.quick-stash-btn:hover { border-color: #98c379; color: #98c379; }
.quick-stash-btn.in { background: #283726; border-color: #98c379; color: #98c379; }
.quick-star-btn:hover { border-color: #d4af37; color: #d4af37; }
.quick-star-btn.active { background: #3d341d; border-color: #d4af37; color: #d4af37; }

/* 缩略图容器：锁定高度与长宽比，彻底告别压扁 */
.card-thumb {
  position: relative;
  width: 100%;
  height: var(--thumb-height, 168px);
  min-height: 160px;
  max-height: 260px;
  background: #0e0e0e;
  overflow: hidden;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.card-thumb img {
  width: 100%;
  height: 100%;
  display: block;
  transition: transform 0.25s ease;
}
.card-thumb img.contain {
  object-fit: contain;
  background: radial-gradient(circle, #1a1a1a 0%, #0c0c0c 100%);
}
.card-thumb img.cover { object-fit: cover; }
.map-card:hover .card-thumb img { transform: scale(1.03); }

/* 变体徽章 */
.variant-badge {
  position: absolute;
  bottom: 8px;
  left: 8px;
  background: rgba(212, 175, 55, 0.9);
  color: #141414;
  font-size: 10px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 0;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.6);
  z-index: 5;
}

/* 变体划轨 */
.variant-scrubber {
  height: 10px;
  background: #161616;
  border-bottom: 1px solid #252525;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 0 8px;
}
.scrub-dot {
  width: 6px;
  height: 6px;
  border-radius: 0;
  background: #444;
  cursor: pointer;
  transition: all 0.15s;
}
.scrub-dot:hover, .scrub-dot.active {
  background: #d4af37;
  transform: scale(1.4);
}

.badges-overlay {
  position: absolute;
  top: 8px;
  right: 8px;
  display: flex;
  gap: 4px;
  z-index: 5;
}
.grid-badge, .dim-badge {
  padding: 2px 6px;
  border-radius: 0;
  font-size: 10px;
  font-weight: 700;
  backdrop-filter: blur(4px);
}
.grid-badge.grid { background: rgba(46, 125, 50, 0.9); color: #fff; }
.grid-badge.ngrid { background: rgba(70, 70, 70, 0.9); color: #ccc; }
.dim-badge {
  background: rgba(0, 0, 0, 0.8);
  color: #d4af37;
  border: 1px solid #d4af37;
}

/* 卡片信息 */
.card-info {
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
}
.card-title {
  font-size: 13px;
  font-weight: 600;
  color: #ededed;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.card-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: #777;
}
.card-category { max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.card-tags { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 4px; }
.mini-tag {
  font-size: 10px;
  border: 1px solid;
  border-radius: 0;
  padding: 1px 6px;
  cursor: pointer;
  background: rgba(0, 0, 0, 0.3);
}
.mini-tag:hover { filter: brightness(1.2); }

.load-more-hint {
  grid-column: 1 / -1;
  text-align: center;
  padding: 24px;
  color: #888;
  font-size: 13px;
}

/* 矩形框选遮罩 */
.selection-box {
  position: absolute;
  border: 1px dashed #d4af37;
  background: rgba(212, 175, 55, 0.15);
  pointer-events: none;
  z-index: 100;
}

/* 底部批量控制条 */
.batch-bar {
  position: absolute;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  max-width: calc(100% - 32px);
  background: #1a1a1ae6;
  backdrop-filter: blur(12px);
  border: 1px solid #d4af37;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.8), 0 0 16px rgba(212, 175, 55, 0.25);
  border-radius: 0;
  padding: 10px 20px;
  z-index: 200;
}
.batch-bar-content { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px 16px; }
.batch-count strong { color: #d4af37; font-size: 15px; }
.batch-actions { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 8px; }
.batch-divider { width: 1px; height: 20px; background: #3d3d3d; }
.btn-batch {
  background: #242424;
  border: 1px solid #3d3d3d;
  color: #eee;
  padding: 6px 12px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
  transition: all 0.15s;
}
.btn-batch:hover { background: #333; color: #fff; }
.btn-batch.btn-accent {
  background: #2b2515;
  border-color: #d4af37;
  color: #e5c07b;
}
.btn-batch.btn-accent:hover { background: #3d341d; color: #fff; }
.btn-batch.btn-gold {
  background: #d4af37;
  border-color: #d4af37;
  color: #141414;
}
.btn-batch.btn-gold:hover { background: #e5c07b; }

/* 底部临时手牌抽屉 (Tactical Stash / Hand Deck) */
.stash-drawer {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: #161616f2;
  backdrop-filter: blur(14px);
  border-top: 1px solid #d4af37;
  box-shadow: 0 -8px 30px rgba(0, 0, 0, 0.8), 0 0 16px rgba(212, 175, 55, 0.2);
  z-index: 150;
  display: flex;
  flex-direction: column;
  max-height: 220px;
}
.stash-header {
  height: 42px;
  padding: 0 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #282828;
  color: #d4af37;
}
.stash-title { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.stash-sub { font-size: 11px; color: #888; margin-left: 6px; }
.stash-tools { display: flex; align-items: center; gap: 10px; }
.btn-stash-tool {
  background: #222;
  border: 1px solid #383838;
  color: #ccc;
  padding: 4px 10px;
  border-radius: 0;
  cursor: pointer;
  font-size: 11px;
}
.btn-stash-tool:hover { border-color: #d4af37; color: #d4af37; }
.btn-stash-tool.btn-danger-text:hover { border-color: #e06c75; color: #e06c75; }
.btn-close-stash {
  background: none;
  border: none;
  color: #888;
  cursor: pointer;
  font-size: 12px;
}
.btn-close-stash:hover { color: #eee; }

.stash-body {
  padding: 12px 18px;
  display: flex;
  gap: 14px;
  overflow-x: auto;
  align-items: center;
}
.stash-empty { color: #777; font-size: 12px; padding: 20px; width: 100%; text-align: center; }
.stash-card {
  width: 140px;
  height: 120px;
  background: #1f1f1f;
  border: 1px solid #333;
  border-radius: 0;
  overflow: hidden;
  flex-shrink: 0;
  cursor: pointer;
  position: relative;
  display: flex;
  flex-direction: column;
  transition: all 0.15s;
}
.stash-card:hover {
  transform: translateY(-2px);
  border-color: #d4af37;
  box-shadow: 0 4px 12px rgba(212, 175, 55, 0.25);
}
.stash-card img {
  width: 100%;
  height: 80px;
  object-fit: cover;
  background: #111;
}
.stash-card-info {
  padding: 4px 6px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 10px;
}
.stash-card-title {
  color: #eee;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 85px;
  font-weight: 600;
}
.stash-card-dim { color: #d4af37; font-weight: 700; }
.stash-card-del {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 18px;
  height: 18px;
  border-radius: 0;
  background: rgba(0, 0, 0, 0.7);
  border: none;
  color: #aaa;
  cursor: pointer;
  font-size: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.stash-card-del:hover { background: #e06c75; color: #fff; }

.stash-slide-enter-active, .stash-slide-leave-active { transition: all 0.25s ease-out; }
.stash-slide-enter-from, .stash-slide-leave-to { transform: translateY(100%); }

.slide-up-enter-active, .slide-up-leave-active { transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1); }
.slide-up-enter-from, .slide-up-leave-to { opacity: 0; transform: translate(-50%, 20px); }

/* ==================== 右侧抽屉：单图属性检查器 ==================== */
.inspector {
  width: 360px;
  background: #181818;
  border-left: 1px solid #262626;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}
.inspector-header {
  height: 52px;
  padding: 0 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #262626;
  color: #d4af37;
}
.inspector-header h3 { font-size: 14px; font-weight: 700; margin: 0; }
.btn-close {
  background: none;
  border: none;
  color: #888;
  cursor: pointer;
  font-size: 16px;
  padding: 4px;
}
.btn-close:hover { color: #d4af37; }

.inspector-body {
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}
.inspector-quick-row {
  display: flex;
  gap: 8px;
}
.btn-inspector-action {
  flex: 1;
  background: #222;
  border: 1px solid #383838;
  color: #ccc;
  padding: 7px;
  border-radius: 0;
  cursor: pointer;
  font-size: 11px;
  font-weight: 600;
  transition: all 0.15s;
}
.btn-inspector-action:hover { border-color: #d4af37; color: #d4af37; }
.btn-inspector-action.active {
  background: #332914;
  border-color: #d4af37;
  color: #d4af37;
}

.form-group label {
  display: block;
  font-size: 11px;
  color: #888;
  margin-bottom: 6px;
  font-weight: 600;
}
.form-group input, .tag-select {
  width: 100%;
  background: #121212;
  border: 1px solid #333;
  color: #ededed;
  padding: 8px 10px;
  border-radius: 0;
  font-size: 12px;
  outline: none;
  box-sizing: border-box;
}
.form-group input:focus, .tag-select:focus { border-color: #d4af37; }
.readonly-text { font-size: 12px; color: #ccc; word-break: break-all; }
.path-box {
  background: #121212;
  padding: 7px 10px;
  border-radius: 0;
  border: 1px solid #2a2a2a;
  font-family: monospace;
}
.readonly-sub {
  font-size: 10px;
  color: #666;
  margin-top: 4px;
  word-break: break-all;
  font-family: monospace;
}

.map-tag-editor {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-bottom: 8px;
}
.tag-pill {
  font-size: 11px;
  background: #222222;
  border: 1px solid;
  border-radius: 0;
  padding: 3px 8px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.del-tag { cursor: pointer; color: #888; font-size: 11px; }
.del-tag:hover { color: #e06c75; }
.no-tags-tip { font-size: 11px; color: #666; font-style: italic; }

.tag-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 5px;
}
.tag-count-hint {
  font-size: 11px;
  color: #888;
}

.tag-input-row {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
}
.tag-input-row input {
  flex: 1;
  background: #181818;
  border: 1px solid #333;
  color: #ededed;
  padding: 6px 10px;
  border-radius: 0;
  font-size: 12px;
}
.tag-input-row input:focus {
  border-color: #d4af37;
  outline: none;
}
.btn-tag-add {
  background: #2a2618;
  border: 1px solid #d4af37;
  color: #e5c07b;
  font-size: 12px;
  font-weight: 600;
  padding: 5px 12px;
  border-radius: 0;
  cursor: pointer;
  transition: all 0.2s;
}
.btn-tag-add:hover:not(:disabled) {
  background: #d4af37;
  color: #141414;
}
.btn-tag-add:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  border-color: #444;
  color: #777;
}

.available-tags-shelf {
  background: rgba(0, 0, 0, 0.25);
  border: 1px dashed #333;
  border-radius: 0;
  padding: 7px 9px;
  margin-bottom: 12px;
}
.shelf-label {
  display: block;
  font-size: 10px;
  color: #888;
  margin-bottom: 5px;
}
.shelf-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}
.shelf-chip {
  font-size: 11px;
  background: #1a1a1a;
  border: 1px solid;
  border-radius: 0;
  padding: 2px 7px;
  cursor: pointer;
  transition: all 0.15s;
  opacity: 0.85;
}
.shelf-chip:hover {
  opacity: 1;
  transform: scale(1.05);
  background: #262626;
}

.batch-custom-tag-row {
  display: flex;
  gap: 6px;
  margin: 8px 0 10px;
}
.batch-custom-tag-row input {
  flex: 1;
  background: #161616;
  border: 1px solid #333;
  color: #eee;
  padding: 6px 10px;
  border-radius: 0;
  font-size: 12px;
}
.batch-custom-tag-row input:focus {
  border-color: #d4af37;
  outline: none;
}

.broken-thumb-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #161616;
  color: #888;
  font-size: 11px;
  gap: 4px;
  pointer-events: none;
}
.broken-thumb-placeholder .icon {
  font-size: 20px;
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin-top: 10px;
}
.btn-primary {
  background: linear-gradient(180deg, #d4af37 0%, #b89327 100%);
  color: #141414;
  font-weight: 700;
  border: none;
  padding: 10px;
  border-radius: 0;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.15s;
}
.btn-primary:hover {
  background: #e5c07b;
  box-shadow: 0 0 12px rgba(212, 175, 55, 0.4);
}
.btn-secondary {
  background: #222222;
  color: #ccc;
  border: 1px solid #383838;
  padding: 9px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
  transition: all 0.15s;
}
.btn-secondary:hover { border-color: #d4af37; color: #d4af37; }
.btn-secondary.btn-danger-tone:hover { border-color: #e06c75; color: #e06c75; }

/* ==================== 内置缩放漫游画布 ==================== */
.canvas-roam-modal {
  position: fixed;
  inset: 0;
  background: #0a0a0a;
  z-index: 1000;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.roam-top-bar {
  height: 48px;
  background: #141414;
  border-bottom: 1px solid #282828;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  color: #d4af37;
  z-index: 10;
  flex-shrink: 0;
}
.roam-meta { display: flex; align-items: center; gap: 12px; font-size: 13px; }
.roam-title { font-weight: 700; color: #ededed; }
.roam-res {
  background: #252525;
  color: #aaa;
  padding: 2px 7px;
  border-radius: 0;
  font-size: 11px;
}
.roam-dim { color: #d4af37; font-size: 12px; }

/* 漫游模式下变体切换 */
.roam-variant-switcher {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-left: 12px;
  border-left: 1px solid #333;
  padding-left: 12px;
}
.switcher-label { font-size: 11px; color: #888; }
.btn-roam-variant {
  background: #222;
  border: 1px solid #383838;
  color: #aaa;
  padding: 2px 7px;
  border-radius: 0;
  cursor: pointer;
  font-size: 11px;
}
.btn-roam-variant.active {
  background: #332914;
  border-color: #d4af37;
  color: #d4af37;
  font-weight: 700;
}

.roam-controls { display: flex; align-items: center; gap: 8px; }
.roam-zoom-badge {
  font-size: 12px;
  font-weight: 700;
  color: #d4af37;
  background: #201b10;
  border: 1px solid #554418;
  padding: 3px 8px;
  border-radius: 0;
}
.btn-roam-tool {
  background: #222222;
  border: 1px solid #383838;
  color: #ccc;
  padding: 5px 10px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
}
.btn-roam-tool:hover { border-color: #d4af37; color: #d4af37; }
.btn-close-roam { background: #332020; border-color: #663333; color: #e06c75; }
.btn-close-roam:hover { background: #e06c75; color: #141414; }

.roam-viewport {
  flex: 1;
  position: relative;
  overflow: hidden;
  cursor: grab;
}
.roam-viewport:active { cursor: grabbing; }

.roam-transform-layer {
  position: absolute;
  top: 0;
  left: 0;
  will-change: transform;
}
.roam-transform-layer img {
  display: block;
  box-shadow: 0 0 30px rgba(0, 0, 0, 0.9);
}

.roam-bottom-bar {
  height: 44px;
  background: #141414;
  border-top: 1px solid #282828;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  z-index: 10;
  flex-shrink: 0;
}
.roam-nav-btns { display: flex; align-items: center; gap: 10px; }
.btn-roam-nav {
  background: #222;
  border: 1px solid #383838;
  color: #ccc;
  padding: 4px 10px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
}
.btn-roam-nav:hover:not(:disabled) { border-color: #d4af37; color: #d4af37; }
.btn-roam-nav:disabled { opacity: 0.4; cursor: not-allowed; }
.roam-index-tip { font-size: 12px; color: #888; }
.roam-hint-keys { font-size: 11px; color: #666; }

/* ==================== 模态框通用暗夜金样式 ==================== */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 500;
}
.modal-card {
  width: 480px;
  background: #1c1c1c;
  border: 1px solid #3d351b;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.9), 0 0 20px rgba(212, 175, 55, 0.2);
  border-radius: 0;
  overflow: hidden;
}
.modal-card-wide { width: 560px; }
.modal-header {
  height: 48px;
  padding: 0 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #282828;
  color: #d4af37;
}
.modal-header h3 { font-size: 14px; font-weight: 700; margin: 0; }
.modal-body {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.modal-desc { font-size: 12px; color: #aaa; line-height: 1.5; margin: 0; }

.input-with-btn { display: flex; gap: 8px; }
.input-with-btn input {
  flex: 1;
  background: #121212;
  border: 1px solid #333;
  color: #eee;
  padding: 8px 12px;
  border-radius: 0;
  font-size: 12px;
  outline: none;
}
.input-with-btn input:focus { border-color: #d4af37; }
.btn-browse {
  background: #282828;
  border: 1px solid #383838;
  color: #e5c07b;
  padding: 0 14px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
}
.btn-browse:hover { border-color: #d4af37; }

.source-quick-presets, .preset-subdirs {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  font-size: 11px;
}
.preset-label { color: #888; }
.btn-preset {
  background: #252525;
  border: 1px solid #383838;
  color: #aaa;
  padding: 3px 8px;
  border-radius: 0;
  cursor: pointer;
  font-size: 11px;
}
.btn-preset:hover { border-color: #d4af37; color: #d4af37; }

.warning-alert {
  display: flex;
  gap: 10px;
  background: #2a2211;
  border: 1px solid #d4af37;
  padding: 12px;
  border-radius: 0;
  color: #e5c07b;
  font-size: 12px;
  line-height: 1.5;
}
.alert-icon { font-size: 18px; }

.batch-tag-mode {
  display: flex;
  gap: 20px;
  font-size: 12px;
  color: #ccc;
  margin-bottom: 6px;
}
.batch-tag-selector {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  max-height: 180px;
  overflow-y: auto;
  padding: 8px;
  background: #141414;
  border: 1px solid #282828;
  border-radius: 0;
}

.color-picker-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.color-input {
  width: 36px;
  height: 36px;
  padding: 0;
  border: none;
  background: none;
  cursor: pointer;
}
.color-text-input {
  width: 120px;
  background: #121212;
  border: 1px solid #333;
  color: #eee;
  padding: 7px 10px;
  border-radius: 0;
  font-size: 12px;
}
.color-preview {
  width: 34px;
  height: 24px;
  border-radius: 0;
  border: 1px solid #444;
}
.preset-colors { display: flex; gap: 8px; margin-top: 8px; }
.color-dot {
  width: 20px;
  height: 20px;
  border-radius: 0;
  cursor: pointer;
  border: 1px solid rgba(255, 255, 255, 0.2);
  transition: transform 0.15s;
}
.color-dot:hover { transform: scale(1.2); }

.modal-footer {
  height: 52px;
  background: #171717;
  border-top: 1px solid #282828;
  padding: 0 18px;
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 10px;
}
.btn-modal-cancel {
  background: #242424;
  border: 1px solid #383838;
  color: #ccc;
  padding: 7px 14px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
}
.btn-modal-confirm {
  background: #3a311b;
  border: 1px solid #d4af37;
  color: #e5c07b;
  padding: 7px 16px;
  border-radius: 0;
  cursor: pointer;
  font-size: 12px;
  font-weight: 700;
}
.btn-modal-confirm:hover:not(:disabled) { background: #d4af37; color: #141414; }
.btn-modal-confirm:disabled { opacity: 0.4; cursor: not-allowed; }
.btn-modal-danger {
  background: none;
  border: none;
  color: #e06c75;
  cursor: pointer;
  font-size: 12px;
  margin-right: auto;
}
.btn-modal-danger:hover { text-decoration: underline; }

/* 全局 Toast 提示 */
.toast-bar {
  position: fixed;
  bottom: 24px;
  right: 24px;
  background: #1e1e1e;
  border: 1px solid #d4af37;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.8), 0 0 12px rgba(212, 175, 55, 0.3);
  color: #e5c07b;
  padding: 10px 18px;
  border-radius: 0;
  font-size: 13px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
  z-index: 2000;
}
.btn-settings-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #252525;
  border: 1px solid #3d3d3d;
  color: #ddd;
  font-size: 13px;
  font-weight: 500;
  padding: 6px 14px;
  border-radius: 0;
  cursor: pointer;
  transition: all 0.2s ease;
}
.btn-settings-toggle:hover {
  background: #333333;
  border-color: #d4af37;
  color: #e5c07b;
}

/* ==================== 重新排版的右侧控制台样式 ==================== */
.inspector-title-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}
.inspector-badge-icon {
  font-size: 20px;
}
.inspector-title-text h3 {
  margin: 0;
  font-size: 15px;
  color: #ededed;
  font-weight: 700;
}
.inspector-sub {
  font-size: 11px;
  color: #888;
}

.inspector-section {
  background: #181818;
  border: 1px solid #282828;
  border-radius: 0;
  padding: 12px;
  margin-bottom: 12px;
}
.inspector-section .section-title {
  font-size: 12px;
  font-weight: 700;
  color: #e5c07b;
  margin-bottom: 10px;
  letter-spacing: 0.5px;
}

.input-with-mini-btn {
  display: flex;
  gap: 6px;
}
.input-with-mini-btn input {
  flex: 1;
}
.btn-mini-save {
  background: #282312;
  border: 1px solid #d4af37;
  color: #e5c07b;
  font-size: 11px;
  font-weight: 600;
  padding: 0 10px;
  border-radius: 0;
  cursor: pointer;
  white-space: nowrap;
}
.btn-mini-save:hover {
  background: #d4af37;
  color: #141414;
}

.path-info-box {
  background: #141414;
  border: 1px solid #262626;
  border-radius: 0;
  padding: 8px 10px;
}
.path-filename {
  font-size: 12px;
  font-family: monospace;
  color: #ededed;
  word-break: break-all;
  margin-bottom: 6px;
}
.path-specs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.spec-pill {
  font-size: 10px;
  background: #222;
  color: #aaa;
  padding: 2px 7px;
  border-radius: 0;
  border: 1px solid #333;
}

.tag-group-box {
  background: #141414;
  border: 1px solid #262626;
  border-radius: 0;
  padding: 9px 10px;
  margin-bottom: 8px;
}
.tag-group-box.theme-tags-box {
  margin-bottom: 0;
}
.tag-group-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}
.tag-group-title {
  font-size: 11px;
  color: #aaa;
  font-weight: 600;
}
.tag-mode-indicator {
  font-size: 10px;
  color: #777;
  background: #202020;
  padding: 1px 6px;
  border-radius: 0;
}
.tag-mode-indicator.multi {
  color: #56b6c2;
  background: rgba(86, 182, 194, 0.15);
}

.segmented-tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}
.btn-segment-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  background: #1e1e1e;
  border: 1px solid #333;
  color: #ccc;
  padding: 4px 9px;
  border-radius: 0;
  cursor: pointer;
  transition: all 0.15s ease;
}
.btn-segment-tag:hover {
  border-color: #d4af37;
  color: #fff;
  background: #282828;
}
.btn-segment-tag.active {
  background: #2a2414;
  border-color: #d4af37;
  color: #f1c40f;
  font-weight: 600;
  box-shadow: 0 0 6px rgba(212, 175, 55, 0.25);
}
.btn-segment-tag .tag-icon {
  font-size: 12px;
}
.btn-segment-tag .active-check {
  font-size: 10px;
  margin-left: 2px;
  color: #d4af37;
  font-weight: bold;
}

/* ==================== 工具设置模态框样式 ==================== */
.modal-settings {
  max-width: 680px;
  width: 90vw;
  max-height: 85vh;
  display: flex;
  flex-direction: column;
}
.modal-title-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}
.modal-title-wrap h3 {
  margin: 0;
  font-size: 16px;
  color: #e5c07b;
}

.settings-tabs {
  display: flex;
  gap: 6px;
  padding: 0 20px;
  border-bottom: 1px solid #282828;
  background: #181818;
}
.settings-tab-btn {
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: #888;
  font-size: 13px;
  font-weight: 600;
  padding: 12px 14px;
  cursor: pointer;
  transition: all 0.2s;
}
.settings-tab-btn:hover {
  color: #ededed;
}
.settings-tab-btn.active {
  color: #d4af37;
  border-bottom-color: #d4af37;
}

.settings-content {
  padding: 20px;
  overflow-y: auto;
  flex: 1;
}
.settings-pane {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.settings-heading {
  display: block;
  font-size: 13px;
  font-weight: 700;
  color: #ededed;
  margin-bottom: 4px;
}
.settings-desc {
  font-size: 11px;
  color: #888;
  margin: 0 0 12px 0;
  line-height: 1.4;
}

.theme-picker-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 12px;
}
.theme-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  background: #1a1a1a;
  border: 2px solid #2c2c2c;
  border-radius: 0;
  padding: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
}
.theme-card:hover {
  border-color: #555;
}
.theme-card.active {
  border-color: #d4af37;
  background: #201e17;
}
.theme-preview {
  height: 60px;
  border-radius: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  padding: 6px;
  gap: 4px;
}
.dark-gold-preview {
  background: #141414;
  border: 1px solid #333;
}
.dark-gold-preview .preview-bar {
  height: 10px;
  background: #1e1e1e;
  border-bottom: 2px solid #d4af37;
}
.dark-gold-preview .preview-box {
  flex: 1;
  background: #1c1c1c;
  border: 1px solid #2e2e2e;
}
.parchment-preview {
  background: #f2eee5;
  border: 1px solid #d4ccbd;
}
.parchment-preview .preview-bar {
  height: 10px;
  background: #e8e3d6;
  border-bottom: 2px solid #b8860b;
}
.parchment-preview .preview-box {
  flex: 1;
  background: #faf8f4;
  border: 1px solid #ded6c8;
}

.theme-name {
  font-size: 13px;
  font-weight: 700;
  color: #ededed;
}
.theme-sub {
  font-size: 11px;
  color: #888;
}
.theme-radio {
  font-size: 11px;
  font-weight: 600;
  color: #d4af37;
  margin-top: 4px;
}

.toggle-rule-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.toggle-rule-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #181818;
  border: 1px solid #282828;
  border-radius: 0;
  padding: 12px 14px;
  gap: 14px;
}
.rule-text {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.rule-title {
  font-size: 13px;
  font-weight: 600;
  color: #ededed;
}
.rule-hint {
  font-size: 11px;
  color: #777;
}
.rule-status {
  font-size: 11px;
  font-weight: 600;
  color: #aaa;
  min-width: 55px;
  text-align: right;
}

/* Switch 控件 */
.switch {
  position: relative;
  display: inline-block;
  width: 44px;
  height: 24px;
}
.switch input {
  opacity: 0;
  width: 0;
  height: 0;
}
.slider {
  position: absolute;
  cursor: pointer;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: #333;
  transition: .25s;
}
.slider:before {
  position: absolute;
  content: "";
  height: 18px;
  width: 18px;
  left: 3px;
  bottom: 3px;
  background-color: white;
  transition: .25s;
}
input:checked + .slider {
  background-color: #d4af37;
}
input:checked + .slider:before {
  transform: translateX(20px);
}
.slider.round {
  border-radius: 0;
}
.slider.round:before {
  border-radius: 0;
}

/* About 作者样式 */
.about-hero {
  display: flex;
  align-items: center;
  gap: 16px;
  background: linear-gradient(135deg, #222018 0%, #171717 100%);
  border: 1px solid #4a3e21;
  border-radius: 0;
  padding: 16px;
  margin-bottom: 8px;
}
.author-badge-icon {
  font-size: 38px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.brand-logo-img {
  width: 28px;
  height: 28px;
  object-fit: contain;
  background: #f5f0e3;
  border: 1px solid #4a3e21;
  border-radius: 4px;
  padding: 2px;
  flex-shrink: 0;
}
.author-logo-img {
  width: 48px;
  height: 48px;
  object-fit: contain;
  background: #f5f0e3;
  border: 1px solid #4a3e21;
  border-radius: 6px;
  padding: 3px;
}
.author-title {
  font-size: 14px;
  font-weight: 700;
  color: #e5c07b;
  margin-bottom: 3px;
}
.author-name {
  font-size: 13px;
  color: #ededed;
  margin-bottom: 4px;
}
.author-quote {
  font-size: 11px;
  color: #999;
  font-style: italic;
}

.contact-card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 10px;
}
.contact-card {
  background: #181818;
  border: 1px solid #282828;
  border-radius: 0;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.contact-card.wide {
  grid-column: 1 / -1;
}
.contact-header {
  display: flex;
  align-items: center;
  gap: 6px;
}
.contact-label {
  font-size: 11px;
  color: #888;
  font-weight: 600;
}
.contact-val {
  font-size: 14px;
  font-weight: 700;
  color: #ededed;
  font-family: monospace;
}
.contact-val.link-style {
  color: #56b6c2;
  cursor: pointer;
  text-decoration: underline;
}
.contact-val.link-style:hover {
  color: #d4af37;
}
.contact-actions {
  display: flex;
  gap: 6px;
  margin-top: 4px;
}
.btn-copy-chip {
  background: #252525;
  border: 1px solid #3d3d3d;
  color: #ccc;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 0;
  cursor: pointer;
}
.btn-copy-chip:hover {
  background: #333;
  border-color: #d4af37;
  color: #fff;
}
.btn-copy-chip.btn-power {
  background: #2d1c16;
  border-color: #e06c75;
  color: #ff9999;
}
.btn-copy-chip.btn-power:hover {
  background: #e06c75;
  color: #fff;
}

/* 指南与免责声明弹窗样式 */
.modal-guide {
  width: min(760px, 92vw);
}
.guide-pane {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.guide-banner {
  background: linear-gradient(135deg, #222018 0%, #171717 100%);
  border: 1px solid #4a3e21;
  padding: 12px 14px;
}
.guide-banner-title {
  font-size: 13px;
  font-weight: 700;
  color: #e5c07b;
  margin-bottom: 4px;
}
.guide-banner-desc {
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
  color: #cfcfcf;
}
.guide-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.guide-section-title {
  font-size: 12px;
  font-weight: 700;
  color: #e5c07b;
  border-left: 3px solid #d4af37;
  padding-left: 8px;
}
.guide-list {
  margin: 0;
  padding-left: 18px;
  font-size: 12px;
  line-height: 1.65;
  color: #d4d4d4;
}
.guide-list li {
  margin-bottom: 4px;
}
.guide-feature-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 8px;
}
.guide-feature-card {
  background: #181818;
  border: 1px solid #2b2b2b;
  padding: 10px 12px;
}
.guide-feature-name {
  font-size: 12px;
  font-weight: 700;
  color: #e5c07b;
  margin-bottom: 4px;
}
.guide-feature-card p {
  margin: 0;
  font-size: 11px;
  line-height: 1.55;
  color: #bcbcbc;
}
.shortcut-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 6px;
}
.shortcut-item {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #181818;
  border: 1px solid #282828;
  padding: 6px 10px;
  font-size: 11px;
  color: #cccccc;
}
.shortcut-item kbd,
.guide-pane code {
  background: #26231b;
  border: 1px solid #4a3e21;
  color: #e5c07b;
  padding: 1px 5px;
  font-family: monospace;
  font-size: 11px;
}
.disclaimer-card {
  background: #181818;
  border: 1px solid #2c2c2c;
  padding: 10px 12px;
}
.disclaimer-title {
  font-size: 12px;
  font-weight: 700;
  color: #e5c07b;
  margin-bottom: 4px;
}
.disclaimer-card p {
  margin: 0;
  font-size: 12px;
  line-height: 1.65;
  color: #c8c8c8;
}

/* ==================== 羊皮纸明亮底色战术主题 (Parchment Light) ==================== */
.app-container.parchment-light {
  background-color: #f2eee5;
  color: #2b251f;
}
.app-container.parchment-light .title-bar {
  background-color: #e8e3d6;
  border-bottom: 1px solid #d4ccbd;
}
.app-container.parchment-light .brand-name {
  color: #1a1612;
}
.app-container.parchment-light .brand-sub {
  color: #736759;
}
.app-container.parchment-light .badge-version {
  background: #ded6c6;
  color: #65584a;
  border: 1px solid #cbbfac;
}
.app-container.parchment-light .search-box {
  background-color: #faf8f3;
  border: 1px solid #d4ccbd;
}
.app-container.parchment-light .search-box input {
  color: #2b251f;
}
.app-container.parchment-light .search-icon {
  color: #8a7c6c;
}
.app-container.parchment-light .clear-btn {
  color: #8a7c6c;
}
.app-container.parchment-light .kbd-hint {
  background: #e8e2d4;
  color: #6d6050;
  border: 1px solid #d0c7b6;
}

/* 顶栏操作按钮 */
.app-container.parchment-light .btn-primary-action {
  background: linear-gradient(180deg, #b8860b 0%, #996e00 100%);
  border: 1px solid #7c5800;
  color: #ffffff;
  box-shadow: 0 2px 6px rgba(184, 134, 11, 0.25);
}
.app-container.parchment-light .btn-primary-action:hover {
  background: #a47600;
  color: #ffffff;
}
.app-container.parchment-light .btn-stash-toggle {
  background: #e4ddce;
  border: 1px solid #cfc4b2;
  color: #3b3127;
}
.app-container.parchment-light .btn-stash-toggle:hover {
  background: #d8cfbe;
  border-color: #b8860b;
}
.app-container.parchment-light .btn-stash-toggle.active {
  background: #e8dfcc;
  border-color: #b8860b;
  color: #7b5800;
}
.app-container.parchment-light .stash-count-badge {
  background: #d0c5b0;
  color: #3b3127;
}
.app-container.parchment-light .btn-stash-toggle.active .stash-count-badge {
  background: #b8860b;
  color: #ffffff;
}
.app-container.parchment-light .btn-settings-toggle {
  background: #e4ddce;
  border-color: #cfc4b2;
  color: #3b3228;
}
.app-container.parchment-light .btn-settings-toggle:hover {
  background: #d8cfbe;
  border-color: #b8860b;
  color: #1f1a16;
}

/* 侧边栏与视图导航 */
.app-container.parchment-light .sidebar {
  background-color: #ece6d8;
  border-right: 1px solid #d4ccbd;
}
.app-container.parchment-light .sidebar .section-title {
  color: #65584a;
}
.app-container.parchment-light .btn-text-action {
  color: #8c6400;
}
.app-container.parchment-light .btn-text-action:hover {
  color: #5c4200;
}
.app-container.parchment-light .quick-view-item {
  background: #e0d8c7;
  color: #3b3127;
  border: 1px solid #d0c5b2;
}
.app-container.parchment-light .quick-view-item:hover {
  background: #d6ccb9;
}
.app-container.parchment-light .quick-view-item.active {
  background: #e8dfcc;
  border-color: #b8860b;
  color: #7b5800;
  font-weight: 600;
}
.app-container.parchment-light .count-badge {
  background: #d2c7b4;
  color: #3b3127;
}
.app-container.parchment-light .count-badge.gold {
  background: #f0deb0;
  color: #8c6400;
  font-weight: 700;
}
.app-container.parchment-light .count-badge.accent {
  background: #d8e5cd;
  color: #2b5d22;
  font-weight: 700;
}
.app-container.parchment-light .quick-view-item.active .count-badge {
  background: #b8860b;
  color: #ffffff;
}

/* 源目录列表项 */
.app-container.parchment-light .source-item {
  background: #e0d8c7;
  border: 1px solid #d0c5b2;
  color: #3b3127;
}
.app-container.parchment-light .source-item:hover {
  background: #d6ccb9;
}
.app-container.parchment-light .source-item.active {
  background: #e8dfcc;
  border-color: #b8860b;
  color: #7b5800;
}
.app-container.parchment-light .src-name {
  color: #3b3127;
}
.app-container.parchment-light .remove-src {
  color: #887a6a;
}
.app-container.parchment-light .remove-src:hover {
  color: #c0392b;
}

/* 侧边栏药丸按钮 */
.app-container.parchment-light .pill-btn {
  background: #ded6c5;
  border-color: #cbbfac;
  color: #44382c;
}
.app-container.parchment-light .pill-btn:hover {
  background: #d5cbba;
}
.app-container.parchment-light .pill-btn.active {
  background: #b8860b;
  color: #ffffff;
  border-color: #946c00;
}
.app-container.parchment-light .logic-switch {
  background: #e2dbcb;
  border: 1px solid #cfc4b2;
}
.app-container.parchment-light .logic-btn {
  color: #65584a;
}
.app-container.parchment-light .logic-btn:hover {
  color: #1a1612;
}
.app-container.parchment-light .logic-btn.active {
  background: #b8860b;
  color: #ffffff;
}
.app-container.parchment-light .tag-meta-tip {
  color: #7a6e60;
}
.app-container.parchment-light .tag-meta-tip kbd {
  background: #e2dac9;
  color: #3b3127;
  border: 1px solid #cfc4b2;
}
.app-container.parchment-light .btn-clear-tags {
  color: #8c6400;
}
.app-container.parchment-light .tag-capsule {
  background: #faf8f3;
  border: 1px solid #cfc4b2;
}
.app-container.parchment-light .tag-count {
  background: #e2dac9;
  color: #5d4f3e;
}

/* 工具栏 */
.app-container.parchment-light .toolbar {
  background-color: #f2eee5;
  border-bottom: 1px solid #dcd5c7;
}
.app-container.parchment-light .status-summary {
  color: #55483a;
}
.app-container.parchment-light .status-summary strong {
  color: #1a1612;
}
.app-container.parchment-light .view-tag-badge.gold {
  background: #f0deb0;
  color: #8c6400;
  border: 1px solid #c49e38;
}
.app-container.parchment-light .view-tag-badge.accent {
  background: #d8e5cd;
  color: #2b5d22;
  border: 1px solid #7ea872;
}
.app-container.parchment-light .btn-tool {
  background: #e4ddce;
  border: 1px solid #cfc4b2;
  color: #3b3127;
}
.app-container.parchment-light .btn-tool:hover {
  background: #d8cfbe;
  border-color: #b8860b;
}
.app-container.parchment-light .btn-tool.active {
  background: #b8860b;
  color: #ffffff;
  border-color: #946c00;
}
.app-container.parchment-light .btn-tool.active span {
  color: #ffffff;
}
.app-container.parchment-light .toggle-dot {
  background: #887a6a;
}
.app-container.parchment-light .toggle-dot.on {
  background: #ffffff;
}
.app-container.parchment-light .fit-mode-toggle {
  background: #e2dbcb;
  border: 1px solid #cfc4b2;
}
.app-container.parchment-light .btn-fit-toggle {
  color: #65584a;
}
.app-container.parchment-light .btn-fit-toggle:hover {
  color: #1a1612;
}
.app-container.parchment-light .btn-fit-toggle.active {
  background: #b8860b;
  color: #ffffff;
}
.app-container.parchment-light .sort-label,
.app-container.parchment-light .slider-label {
  color: #65584a;
}
.app-container.parchment-light .sort-select {
  background: #faf8f5;
  border: 1px solid #cfc4b2;
  color: #2b251f;
}
.app-container.parchment-light .slider-value {
  color: #55483a;
}

/* 地图卡片与核心缩略图区域 (彻底解决黑块与反色上下割裂) */
.app-container.parchment-light .map-card {
  background-color: #faf8f4;
  border: 1px solid #ded6c8;
  box-shadow: 0 4px 12px rgba(60, 50, 40, 0.08);
}
.app-container.parchment-light .map-card:hover {
  border-color: #b8860b;
  box-shadow: 0 6px 18px rgba(184, 134, 11, 0.2);
}
.app-container.parchment-light .map-card.active {
  border-color: #b8860b;
  box-shadow: 0 0 0 2px rgba(184, 134, 11, 0.35);
}
.app-container.parchment-light .card-thumb {
  background-color: #ece6d9;
}
.app-container.parchment-light .card-thumb img.contain {
  background: radial-gradient(circle, #f5f1e8 0%, #e6ded0 100%);
}
.app-container.parchment-light .selection-checkbox {
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(0, 0, 0, 0.25);
  color: #1a1612;
}
.app-container.parchment-light .selection-checkbox:hover {
  border-color: #b8860b;
  background: #ffffff;
}
.app-container.parchment-light .selection-checkbox.checked {
  background: #b8860b;
  border-color: #946c00;
  color: #ffffff;
}
.app-container.parchment-light .quick-stash-btn,
.app-container.parchment-light .quick-star-btn {
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(0, 0, 0, 0.22);
  color: #4a3e32;
}
.app-container.parchment-light .quick-stash-btn:hover {
  border-color: #2b5d22;
  color: #2b5d22;
  background: #ffffff;
}
.app-container.parchment-light .quick-stash-btn.in {
  background: #d8e5cd;
  border-color: #528c46;
  color: #22521a;
}
.app-container.parchment-light .quick-star-btn:hover {
  border-color: #b8860b;
  color: #b8860b;
  background: #ffffff;
}
.app-container.parchment-light .quick-star-btn.active {
  background: #f7e6b8;
  border-color: #b8860b;
  color: #8c6400;
}
.app-container.parchment-light .dim-badge {
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid #c49e38;
  color: #7a5800;
}
.app-container.parchment-light .variant-badge {
  background: rgba(184, 134, 11, 0.9);
  color: #ffffff;
  box-shadow: 0 2px 6px rgba(60, 50, 40, 0.25);
}
.app-container.parchment-light .grid-badge.grid {
  background: #2e7d32;
  color: #ffffff;
}
.app-container.parchment-light .grid-badge.ngrid {
  background: #908474;
  color: #ffffff;
}
.app-container.parchment-light .card-title {
  color: #1f1a16;
}
.app-container.parchment-light .card-meta {
  color: #7a6e60;
}
.app-container.parchment-light .load-more-hint {
  color: #7d7060;
}

/* 底部手牌与批量栏 */
.app-container.parchment-light .batch-bar {
  background: #e8e1d2;
  border-top: 1px solid #d0c5b2;
  box-shadow: 0 -4px 16px rgba(60, 50, 40, 0.15);
}
.app-container.parchment-light .batch-count {
  color: #1a1612;
}
.app-container.parchment-light .btn-batch {
  background: #ded6c5;
  border: 1px solid #cbbfac;
  color: #3b3127;
}
.app-container.parchment-light .btn-batch:hover {
  background: #d4ccb9;
}
.app-container.parchment-light .btn-batch.btn-accent {
  background: #2e7d32;
  border-color: #236326;
  color: #ffffff;
}
.app-container.parchment-light .btn-batch.btn-gold {
  background: #b8860b;
  border-color: #946c00;
  color: #ffffff;
}
.app-container.parchment-light .stash-drawer {
  background: #ede6d8;
  border-top: 2px solid #d0c5b2;
  box-shadow: 0 -6px 20px rgba(60, 50, 40, 0.15);
}
.app-container.parchment-light .stash-header {
  border-bottom: 1px solid #dcd3c2;
}
.app-container.parchment-light .stash-title strong {
  color: #1a1612;
}
.app-container.parchment-light .stash-sub {
  color: #736759;
}
.app-container.parchment-light .stash-card {
  background: #faf8f4;
  border: 1px solid #ded6c8;
}
.app-container.parchment-light .stash-card-title {
  color: #1a1612;
}
.app-container.parchment-light .stash-card-dim {
  color: #8c6400;
}
.app-container.parchment-light .btn-stash-tool,
.app-container.parchment-light .btn-close-stash {
  background: #dfd7c5;
  border: 1px solid #cac0ad;
  color: #3b3127;
}
.app-container.parchment-light .btn-stash-tool:hover,
.app-container.parchment-light .btn-close-stash:hover {
  background: #d3c9b5;
}

/* 右侧检视抽屉 */
.app-container.parchment-light .inspector {
  background-color: #f8f6f0;
  border-left: 1px solid #d4ccbd;
  box-shadow: -6px 0 24px rgba(60, 50, 40, 0.12);
}
.app-container.parchment-light .inspector-header {
  border-bottom: 1px solid #ded6c8;
}
.app-container.parchment-light .inspector-title-text h3 {
  color: #2b251f;
}
.app-container.parchment-light .inspector-section {
  background: #f1ebd8;
  border: 1px solid #ded5c4;
}
.app-container.parchment-light .section-title {
  color: #2b251f;
}
.app-container.parchment-light .form-group label {
  color: #65584a;
}
.app-container.parchment-light input,
.app-container.parchment-light select {
  background-color: #faf8f5;
  border-color: #cfc5b3;
  color: #2b251f;
}
.app-container.parchment-light .btn-mini-save {
  background: #b8860b;
  color: #ffffff;
  border: 1px solid #946c00;
}
.app-container.parchment-light .path-info-box {
  background: #e6dfce;
  border-color: #d2c8b4;
}
.app-container.parchment-light .path-filename {
  color: #1f1a16;
}
.app-container.parchment-light .spec-pill {
  background: #dcd4c3;
  color: #4a3e32;
  border-color: #cac0ac;
}
.app-container.parchment-light .tag-group-box {
  background: #e9e2d2;
  border-color: #d6ccba;
}
.app-container.parchment-light .tag-group-title {
  color: #3d3328;
}
.app-container.parchment-light .tag-mode-indicator {
  background: #dcd3c1;
  color: #55483a;
}
.app-container.parchment-light .tag-mode-indicator.multi {
  background: #d8e5cd;
  color: #2b5d22;
}
.app-container.parchment-light .btn-segment-tag {
  background: #faf8f3;
  border-color: #d0c5b0;
  color: #3b3127;
}
.app-container.parchment-light .btn-segment-tag:hover {
  background: #ffffff;
  border-color: #b8860b;
}
.app-container.parchment-light .btn-segment-tag.active {
  background: #b8860b;
  border-color: #946c00;
  color: #ffffff;
}
.app-container.parchment-light .btn-segment-tag.active span {
  color: #ffffff;
}
.app-container.parchment-light .btn-segment-tag .active-check {
  color: #ffffff;
}
.app-container.parchment-light .tag-pill {
  background: #faf8f3;
  border: 1px solid #cfc4b2;
}
.app-container.parchment-light .del-tag {
  color: #8c7d6d;
}
.app-container.parchment-light .del-tag:hover {
  color: #c0392b;
}
.app-container.parchment-light .tag-input-row input {
  background: #ffffff;
  border: 1px solid #cfc4b2;
  color: #2b251f;
}
.app-container.parchment-light .btn-tag-add {
  background: #b8860b;
  color: #ffffff;
  border: 1px solid #946c00;
}
.app-container.parchment-light .shelf-label {
  color: #65584a;
}
.app-container.parchment-light .shelf-chip {
  background: #faf8f3;
}
.app-container.parchment-light .shelf-chip:hover {
  background: #ffffff;
}
.app-container.parchment-light .btn-primary {
  background: linear-gradient(180deg, #b8860b 0%, #996e00 100%);
  color: #ffffff;
  border: 1px solid #7c5800;
  box-shadow: 0 2px 6px rgba(184, 134, 11, 0.25);
}
.app-container.parchment-light .btn-primary:hover {
  background: #a47600;
}
.app-container.parchment-light .btn-secondary {
  background: #e2dac9;
  border: 1px solid #cbbfac;
  color: #3b3127;
}
.app-container.parchment-light .btn-secondary:hover {
  background: #d5cbba;
  border-color: #b8860b;
}
.app-container.parchment-light .btn-secondary.btn-danger-tone:hover {
  background: #eedad6;
  border-color: #c0392b;
  color: #a93226;
}
.app-container.parchment-light .btn-inspector-action {
  background: #e4ddcd;
  border-color: #ccbfab;
  color: #4a3e32;
}
.app-container.parchment-light .btn-inspector-action:hover {
  background: #d9d1be;
}
.app-container.parchment-light .btn-inspector-action.active {
  background: #b8860b;
  color: #ffffff;
  border-color: #946c00;
}

/* 模态框与弹窗 */
.app-container.parchment-light .modal-card {
  background-color: #f8f6f0;
  border: 1px solid #d4ccbd;
  color: #2b251f;
}
.app-container.parchment-light .modal-header {
  border-bottom: 1px solid #ded6c8;
}
.app-container.parchment-light .modal-title-wrap h3 {
  color: #2b251f;
}
.app-container.parchment-light .warning-alert {
  background: #fbf0d9;
  border: 1px solid #e2be7a;
  color: #664d12;
}
.app-container.parchment-light .warning-alert strong {
  color: #4a380b;
}
.app-container.parchment-light .btn-browse,
.app-container.parchment-light .btn-preset {
  background: #e2dac9;
  border: 1px solid #cbbfac;
  color: #3b3127;
}
.app-container.parchment-light .btn-browse:hover,
.app-container.parchment-light .btn-preset:hover {
  background: #d5cbba;
  border-color: #b8860b;
}
.app-container.parchment-light .btn-modal-cancel {
  background: #e2dac9;
  border: 1px solid #cbbfac;
  color: #3b3127;
}
.app-container.parchment-light .btn-modal-cancel:hover {
  background: #d5cbba;
}
.app-container.parchment-light .btn-modal-confirm {
  background: #b8860b;
  border: 1px solid #946c00;
  color: #ffffff;
}
.app-container.parchment-light .btn-modal-confirm:hover {
  background: #a47600;
}
.app-container.parchment-light .btn-modal-danger {
  background: #e8d0ce;
  border: 1px solid #c99c98;
  color: #922b21;
}

/* 设置面板 */
.app-container.parchment-light .settings-tabs {
  background: #ede6d8;
  border-bottom-color: #d6ccb8;
}
.app-container.parchment-light .settings-tab-btn {
  color: #6d6052;
}
.app-container.parchment-light .settings-tab-btn:hover {
  color: #1f1a16;
}
.app-container.parchment-light .settings-tab-btn.active {
  color: #b8860b;
  border-bottom-color: #b8860b;
}
.app-container.parchment-light .settings-heading {
  color: #1f1a16;
}
.app-container.parchment-light .theme-card {
  background: #f2eee5;
  border-color: #d0c6b4;
}
.app-container.parchment-light .theme-card.active {
  border-color: #b8860b;
  background: #fbf9f4;
}
.app-container.parchment-light .theme-name {
  color: #1f1a16;
}
.app-container.parchment-light .toggle-rule-item {
  background: #eee8d8;
  border-color: #d6ccb8;
}
.app-container.parchment-light .rule-title {
  color: #1f1a16;
}
.app-container.parchment-light .rule-hint {
  color: #6d6052;
}
.app-container.parchment-light .contact-card {
  background: #efe9da;
  border-color: #d6ccb8;
}
.app-container.parchment-light .contact-label {
  color: #6d6052;
}
.app-container.parchment-light .contact-val {
  color: #1f1a16;
}
.app-container.parchment-light .btn-copy-chip {
  background: #dfd7c4;
  border-color: #c9bea8;
  color: #3b3228;
}
.app-container.parchment-light .about-hero,
.app-container.parchment-light .guide-banner {
  background: linear-gradient(135deg, #efe8d8 0%, #e7decb 100%);
  border-color: #cbbda2;
}
.app-container.parchment-light .author-title,
.app-container.parchment-light .guide-banner-title,
.app-container.parchment-light .guide-section-title,
.app-container.parchment-light .guide-feature-name,
.app-container.parchment-light .disclaimer-title {
  color: #7c5815;
}
.app-container.parchment-light .author-name,
.app-container.parchment-light .guide-banner-desc,
.app-container.parchment-light .guide-list,
.app-container.parchment-light .guide-feature-card p,
.app-container.parchment-light .shortcut-item,
.app-container.parchment-light .disclaimer-card p {
  color: #362f27;
}
.app-container.parchment-light .guide-feature-card,
.app-container.parchment-light .shortcut-item,
.app-container.parchment-light .disclaimer-card {
  background: #f5f0e3;
  border-color: #d6ccb8;
}
.app-container.parchment-light .shortcut-item kbd,
.app-container.parchment-light .guide-pane code {
  background: #e8dfc9;
  border-color: #c7b899;
  color: #6d4b11;
}

/* ==================== 拖拽与删除功能专属样式 ==================== */
.map-card.is-dragging {
  opacity: 0.55;
  transform: scale(0.97);
  border-color: #d4af37;
}
.quick-view-item.drop-target-ready,
.source-item.drop-target-ready,
.tag-capsule.drop-target-ready {
  outline: 1px dashed rgba(212, 175, 55, 0.45);
  outline-offset: 1px;
}
.quick-view-item.drop-target-hover,
.source-item.drop-target-hover {
  background: rgba(212, 175, 55, 0.22) !important;
  border-color: #d4af37 !important;
  outline: 2px solid #d4af37;
  box-shadow: 0 0 12px rgba(212, 175, 55, 0.35);
  transform: translateX(3px);
}
.tag-capsule.drop-target-hover {
  outline: 2px solid #d4af37;
  box-shadow: 0 0 10px rgba(212, 175, 55, 0.45);
  transform: scale(1.06);
}

.batch-drag-tip {
  font-size: 11px;
  color: #888;
  font-weight: 400;
  margin-left: 6px;
}
.btn-batch.btn-danger {
  background: #4e2226;
  border-color: #c05660;
  color: #f8b4ba;
}
.btn-batch.btn-danger:hover {
  background: #c05660;
  color: #ffffff;
}

.delete-preview-list {
  margin-bottom: 14px;
}
.delete-preview-label {
  font-size: 12px;
  color: #999;
  margin-bottom: 6px;
}
.delete-preview-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}
.delete-preview-chip {
  font-size: 11px;
  padding: 3px 8px;
  border-radius: 0;
  background: #252525;
  border: 1px solid #383838;
  color: #e0e0e0;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.delete-preview-more {
  font-size: 12px;
  color: #d4af37;
  font-weight: 600;
}
.delete-options-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.delete-option-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 14px;
  border-radius: 0;
  background: #202020;
  border: 1px solid #353535;
  cursor: pointer;
  transition: all 0.15s ease;
}
.delete-option-card:hover {
  background: #2a261b;
  border-color: #d4af37;
}
.delete-option-card.danger:hover {
  background: #331c1e;
  border-color: #e06c75;
}
.delete-opt-icon {
  font-size: 22px;
  width: 34px;
  text-align: center;
  flex-shrink: 0;
}
.delete-opt-title {
  font-size: 14px;
  font-weight: 700;
  color: #ededed;
  margin-bottom: 3px;
}
.delete-option-card.danger .delete-opt-title {
  color: #f08891;
}
.delete-opt-desc {
  font-size: 12px;
  color: #999;
  line-height: 1.4;
}

/* 浅色羊皮纸适配 */
.app-container.parchment-light .quick-view-item.drop-target-hover,
.app-container.parchment-light .source-item.drop-target-hover {
  background: rgba(184, 134, 11, 0.2) !important;
  border-color: #b8860b !important;
  outline-color: #b8860b;
}
.app-container.parchment-light .batch-drag-tip {
  color: #6d6052;
}
.app-container.parchment-light .btn-batch.btn-danger {
  background: #e8d0ce;
  border-color: #c99c98;
  color: #922b21;
}
.app-container.parchment-light .btn-batch.btn-danger:hover {
  background: #c0392b;
  border-color: #922b21;
  color: #ffffff;
}
.app-container.parchment-light .delete-preview-label {
  color: #6d6052;
}
.app-container.parchment-light .delete-preview-chip {
  background: #e9e2d2;
  border-color: #cfc4b2;
  color: #2b251f;
}
.app-container.parchment-light .delete-preview-more {
  color: #8c6400;
}
.app-container.parchment-light .delete-option-card {
  background: #efe9da;
  border-color: #d6ccb8;
}
.app-container.parchment-light .delete-option-card:hover {
  background: #f9f3e3;
  border-color: #b8860b;
}
.app-container.parchment-light .delete-option-card.danger:hover {
  background: #f5dfdd;
  border-color: #c0392b;
}
.app-container.parchment-light .delete-opt-title {
  color: #1f1a16;
}
.app-container.parchment-light .delete-option-card.danger .delete-opt-title {
  color: #a93226;
}
.app-container.parchment-light .delete-opt-desc {
  color: #65584a;
}

/* ==================== 空状态引导、右键菜单、备份与收款码样式 ==================== */
.empty-grid-guide {
  grid-column: 1 / -1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 64px 24px;
  text-align: center;
  color: #999;
}
.empty-grid-guide .empty-icon {
  font-size: 46px;
  margin-bottom: 12px;
  opacity: 0.85;
}
.empty-grid-guide .empty-title {
  font-size: 16px;
  font-weight: 700;
  color: #e0e0e0;
  margin-bottom: 6px;
}
.empty-grid-guide .empty-desc {
  font-size: 13px;
  color: #888;
  margin-bottom: 18px;
}

.card-context-menu {
  position: fixed;
  z-index: 9999;
  min-width: 196px;
  background: #1d1d1d;
  border: 1px solid #3d3522;
  border-radius: 8px;
  padding: 6px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.65);
}
.ctx-header {
  padding: 5px 10px 6px;
  font-size: 11px;
  color: #d4af37;
  font-weight: 700;
  border-bottom: 1px solid #2c2c2c;
  margin-bottom: 4px;
}
.ctx-item {
  padding: 7px 10px;
  font-size: 12.5px;
  color: #e5e5e5;
  border-radius: 5px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  transition: background 0.12s;
}
.ctx-item:hover {
  background: #2c2618;
  color: #e5c07b;
}
.ctx-item.danger {
  color: #f08891;
}
.ctx-item.danger:hover {
  background: #3a1f22;
  color: #ffb3ba;
}
.ctx-divider {
  height: 1px;
  background: #2c2c2c;
  margin: 5px 4px;
}

.backup-actions-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.backup-actions-row .btn-secondary {
  flex: 1;
  min-width: 160px;
}

.donate-qr-card {
  display: flex !important;
  flex-direction: row !important;
  align-items: center;
  gap: 18px;
  padding: 14px 16px !important;
}
.donate-qr-wrap {
  flex-shrink: 0;
  background: #ffffff;
  padding: 6px;
  border-radius: 8px;
  border: 1px solid rgba(212, 175, 55, 0.45);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.donate-qr-img {
  display: block;
  width: 132px;
  height: auto;
  border-radius: 4px;
}
.donate-qr-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.donate-qr-text {
  font-size: 13.5px;
  font-weight: 700;
  color: #e5c07b;
  line-height: 1.5;
}
.donate-qr-sub {
  font-size: 12px;
  color: #999;
  line-height: 1.45;
}

/* 浅色羊皮纸适配 */
.app-container.parchment-light .empty-grid-guide .empty-title {
  color: #1f1a16;
}
.app-container.parchment-light .empty-grid-guide .empty-desc {
  color: #6d6052;
}
.app-container.parchment-light .card-context-menu {
  background: #faf8f3;
  border-color: #cfc4b2;
  box-shadow: 0 8px 24px rgba(60, 50, 40, 0.18);
}
.app-container.parchment-light .ctx-header {
  color: #8c6400;
  border-bottom-color: #e2dac9;
}
.app-container.parchment-light .ctx-item {
  color: #2b251f;
}
.app-container.parchment-light .ctx-item:hover {
  background: #ece4d2;
  color: #7b5800;
}
.app-container.parchment-light .ctx-item.danger {
  color: #a93226;
}
.app-container.parchment-light .ctx-item.danger:hover {
  background: #f5dfdd;
  color: #922b21;
}
.app-container.parchment-light .ctx-divider {
  background: #e2dac9;
}
.app-container.parchment-light .donate-qr-wrap {
  border-color: #cfc4b2;
  box-shadow: 0 2px 8px rgba(60, 50, 40, 0.1);
}
.app-container.parchment-light .donate-qr-text {
  color: #8c6400;
}
.app-container.parchment-light .donate-qr-sub {
  color: #6d6052;
}

.toast-fade-enter-active, .toast-fade-leave-active { transition: all 0.25s ease; }
.toast-fade-enter-from, .toast-fade-leave-to { opacity: 0; transform: translateY(10px); }
</style>
