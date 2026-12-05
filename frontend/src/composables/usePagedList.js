// frontend/src/composables/usePagedList.js
// Shared pagination composable for list views (Search, Matches, Likes, Footprints, Blocks, Chats)

import { computed, ref } from 'vue'

const defaultExtractItems = (d) => (Array.isArray(d) ? d : (d?.results || d?.items || d?.data || []))

/**
 * @param {(page: number, params: Record<string, any>) => Promise<any>} fetcher
 * @param {object} [options]
 * @param {Record<string, any>} [options.initialParams]
 * @param {boolean} [options.immediate]
 * @param {string} [options.errorMessage]
 * @param {(data: any) => Array} [options.extractItems]
 * @param {(data: any) => boolean} [options.extractHasNext]
 * @param {(data: any, list: Array) => number} [options.extractTotal]
 * @param {(item: any) => string | number | null | undefined} [options.getKey]
 */
export function usePagedList(fetcher, options = {}) {
  const {
    initialParams = {},
    immediate = false,
    errorMessage = '読み込みに失敗しました',
    extractItems = defaultExtractItems,
    extractHasNext = (d) => Boolean(d?.next),
    extractTotal = (d, list) => (typeof d?.count === 'number' ? d.count : list.length),
    getKey = null,
  } = options

  const items = ref([])
  const loading = ref(false)
  const loadingMore = ref(false)
  const error = ref('')
  const page = ref(1)
  const hasNext = ref(false)
  const totalCount = ref(0)
  const params = ref({ ...initialParams })

  let requestSeq = 0
  let lastAttemptedPage = 1

  const isBusy = computed(() => loading.value || loadingMore.value)
  const isEmpty = computed(() => !loading.value && !error.value && items.value.length === 0)
  const feedbackState = computed(() => {
    if (loading.value && items.value.length === 0) return 'loading'
    if (error.value && items.value.length === 0) return 'error'
    if (isEmpty.value) return 'empty'
    return null
  })

  function appendRows(existing, incoming) {
    if (!getKey) return [...existing, ...incoming]
    const seen = new Set(existing.map((row) => getKey(row)))
    const merged = [...existing]
    for (const row of incoming) {
      const k = getKey(row)
      if (k == null || !seen.has(k)) {
        if (k != null) seen.add(k)
        merged.push(row)
      }
    }
    return merged
  }

  async function load(pageNum = 1, paramsOverride) {
    if (paramsOverride !== undefined) {
      params.value = { ...paramsOverride }
    }

    const seq = ++requestSeq
    lastAttemptedPage = pageNum
    const isFirstPage = pageNum === 1

    if (isFirstPage) {
      loading.value = true
    } else {
      loadingMore.value = true
    }
    error.value = ''

    try {
      const data = await fetcher(pageNum, params.value)
      if (seq !== requestSeq) return null

      const rows = extractItems(data)
      items.value = isFirstPage ? rows : appendRows(items.value, rows)
      hasNext.value = extractHasNext(data)
      totalCount.value = extractTotal(data, items.value)
      page.value = pageNum
      return data
    } catch (e) {
      if (seq !== requestSeq) return null
      error.value = e?.response?.data?.detail || errorMessage
      return null
    } finally {
      if (seq === requestSeq) {
        loading.value = false
        loadingMore.value = false
      }
    }
  }

  async function loadMore() {
    if (!hasNext.value || isBusy.value) return null
    return load(page.value + 1)
  }

  async function refresh(paramsOverride) {
    return load(1, paramsOverride)
  }

  async function retry() {
    return load(lastAttemptedPage)
  }

  function reset() {
    requestSeq += 1
    lastAttemptedPage = 1
    items.value = []
    loading.value = false
    loadingMore.value = false
    error.value = ''
    page.value = 1
    hasNext.value = false
    totalCount.value = 0
  }

  function removeItem(predicate) {
    const before = items.value.length
    items.value = items.value.filter((item, index) => !predicate(item, index))
    const removed = before - items.value.length
    if (removed > 0) {
      totalCount.value = Math.max(0, totalCount.value - removed)
    }
  }

  if (immediate) {
    load(1)
  }

  return {
    items,
    loading,
    loadingMore,
    isBusy,
    error,
    page,
    hasNext,
    totalCount,
    params,
    isEmpty,
    feedbackState,
    load,
    loadMore,
    refresh,
    retry,
    reset,
    removeItem,
  }
}
