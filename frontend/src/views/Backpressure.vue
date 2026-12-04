<template>
  <div>
    <div class="page-head">
      <div>
        <h1>背压骨</h1>
        <p>硬水位之上的裁决听法：挤旧腾位 与 门口拒收 必须二选一，同窗同听。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>
    <div class="panel" v-if="pol">
      <div class="row">
        <label
          >背压模式
          <select v-model="mode">
            <option value="挤旧">挤旧（挤掉本端最旧行，新笔腾位入缓）</option>
            <option value="拒收">拒收（门口挡下新笔，缓冲成员不动）</option>
            <option value="丢弃">丢弃（硬水位丢新笔，不挤旧）</option>
            <option value="降采样">降采样（稀样跳过支线）</option>
          </select>
        </label>
        <button @click="save">保存背压</button>
      </div>
      <p class="msg">当前：{{ pol.backpressure }} · 硬水位 {{ pol.hard_water }} · 软水位 {{ pol.soft_water }}</p>
      <p class="msg" v-if="pol.backpressure_conclusion">{{ pol.backpressure_conclusion }}</p>
      <p class="msg" :class="{ err }">{{ msg }}</p>
    </div>
    <div class="panel" v-if="evictions.length">
      <h2 style="margin: 0 0 0.5rem">挤旧痕旁读（被挤行的序可核）</h2>
      <table>
        <thead>
          <tr>
            <th>痕id</th>
            <th>脊端</th>
            <th>被挤序</th>
            <th>新笔序</th>
            <th>挤前深</th>
            <th>挤后深</th>
            <th>算法</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="e in evictions" :key="e.id">
            <td class="mono">{{ e.id }}</td>
            <td>{{ e.device_id }}</td>
            <td><span class="tag bad">{{ e.evict_seq }}</span></td>
            <td>{{ e.new_seq }}</td>
            <td>{{ e.depth_before }}</td>
            <td>{{ e.depth_after }}</td>
            <td class="mono">{{ e.algo }}</td>
            <td class="mono">{{ e.at }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";

const pol = ref(null);
const mode = ref("拒收");
const evictions = ref([]);
const msg = ref("");
const err = ref(false);

async function load() {
  pol.value = await api.get("/背压骨");
  mode.value = pol.value.backpressure;
  evictions.value = pol.value.evictions || [];
}
async function save() {
  err.value = false;
  try {
    pol.value = await api.post("/策略页", { backpressure: mode.value });
    evictions.value = pol.value.evictions || [];
    msg.value = "已保存";
    await load();
  } catch (e) {
    err.value = true;
    msg.value = String(e.message || e);
  }
}
onMounted(load);
</script>
