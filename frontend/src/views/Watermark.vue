<template>
  <div>
    <div class="page-head">
      <div>
        <h1>水位读</h1>
        <p>当前缓冲深度相对软硬水位；成员指纹按序集合摘要，不只数条数。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>
    <div class="hero-strip" v-if="w">
      <div class="stat"><b>{{ w.depth }}</b><span>全局深度</span></div>
      <div class="stat"><b>{{ w.soft_water }}</b><span>软水位</span></div>
      <div class="stat"><b>{{ w.hard_water }}</b><span>硬水位</span></div>
      <div class="stat"><b>{{ w.buffer_cap }}</b><span>缓冲上限</span></div>
    </div>
    <div class="panel" v-if="w">
      <p>
        软水位：
        <span class="tag" :class="w.over_soft ? 'warn' : 'ok'">{{ w.over_soft ? "已过" : "未过" }}</span>
        硬水位：
        <span class="tag" :class="w.over_hard ? 'bad' : 'ok'">{{ w.over_hard ? "已过" : "未过" }}</span>
        背压听法：<span class="tag">{{ w.backpressure }}</span>
      </p>
      <p class="mono" style="word-break: break-all">
        全局成员指纹(SHA-256 of 序集合)：{{ w.fingerprint }}
      </p>
      <details>
        <summary>全局序集合（{{ w.seq_set.length }}）</summary>
        <p class="mono">{{ w.seq_set.join(", ") || "（空）" }}</p>
      </details>
    </div>
    <div class="panel" v-for="p in w?.pockets || []" :key="p.device_id">
      <h2 style="margin: 0 0 0.5rem">
        脊端口袋：{{ p.name }}（#{{ p.device_id }} · {{ p.online }}）
      </h2>
      <p>
        深度 <strong>{{ p.depth }}</strong> / 硬水位 {{ p.hard_water }}
        <span class="tag" :class="p.over_hard ? 'bad' : 'ok'">{{ p.over_hard ? "已贴/过硬" : "未硬" }}</span>
      </p>
      <p class="mono">序集合：[{{ p.seq_set.join(", ") || "空" }}]</p>
      <p class="mono" style="word-break: break-all">口袋指纹：{{ p.fingerprint }}</p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
const w = ref(null);
async function load() {
  w.value = await api.get("/水位读");
}
onMounted(load);
</script>
