import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAppStore = defineStore('app', () => {
  const sidebarCollapsed = ref(false)
  const activeMenu = ref('/dashboard')
  
  // 数据导入状态
  const hasImportedData = ref(false)
  const importedDataInfo = ref<{
    fileName: string
    recordCount: number
    importTime: Date
  } | null>(null)

  const toggleSidebar = () => {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  const setActiveMenu = (path: string) => {
    activeMenu.value = path
  }

  // 设置数据已导入
  const setDataImported = (fileName: string, recordCount: number) => {
    hasImportedData.value = true
    importedDataInfo.value = {
      fileName,
      recordCount,
      importTime: new Date()
    }
  }

  // 清除导入状态
  const clearImportedData = () => {
    hasImportedData.value = false
    importedDataInfo.value = null
  }

  // 检查是否有导入的数据
  const checkDataImported = computed(() => hasImportedData.value)

  return {
    sidebarCollapsed,
    activeMenu,
    hasImportedData,
    importedDataInfo,
    toggleSidebar,
    setActiveMenu,
    setDataImported,
    clearImportedData,
    checkDataImported
  }
})
