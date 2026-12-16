import dayjs from 'dayjs'

export const formatBytes = (bytes) => {
  if (!bytes && bytes !== 0) return '-'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export const formatDate = (value, fmt = 'MM-DD HH:mm') =>
  value ? dayjs(value).format(fmt) : '-'

export const RESUME_STATUS = {
  waiting: { label: '等待解析', cls: 'waiting' },
  parsing: { label: '解析中', cls: 'parsing' },
  parsed: { label: '已解析', cls: 'parsed' },
  completed: { label: '已完成', cls: 'completed' },
  failed: { label: '解析失败', cls: 'failed' },
  deleted: { label: '已删除', cls: 'deleted' },
}

export const TASK_STATUS = {
  waiting: { label: '等待中', cls: 'waiting' },
  parsing: { label: '解析中', cls: 'parsing' },
  completed: { label: '已完成', cls: 'completed' },
  failed: { label: '失败', cls: 'failed' },
}

export const JOB_STATUS = {
  active: { label: '启用中', cls: 'active' },
  disabled: { label: '已停用', cls: 'disabled' },
  deleted: { label: '已删除', cls: 'deleted' },
}

const GRADIENTS = [
  'linear-gradient(135deg, #1677ff, #5bcaff)',
  'linear-gradient(135deg, #0ea5e9, #47c8ff)',
  'linear-gradient(135deg, #f59e0b, #f97316)',
  'linear-gradient(135deg, #0f9d76, #34d399)',
  'linear-gradient(135deg, #e5484d, #fb7185)',
  'linear-gradient(135deg, #7c3aed, #db2777)',
]

// 按姓名稳定取色，避免刷新后头像跳色
export const avatarGradient = (name = '') => {
  let sum = 0
  for (const ch of name) sum += ch.charCodeAt(0)
  return GRADIENTS[sum % GRADIENTS.length]
}

export const initial = (name = '') => (name.trim() ? name.trim().slice(0, 1) : '?')

export const tagCategory = {
  技能类: 'skill',
  素质类: 'default',
  经验类: 'default',
}
