export const asList = value => {
  if (Array.isArray(value)) return value
  if (value && Array.isArray(value.records)) return value.records
  return []
}

export const asPage = value => {
  if (value && Array.isArray(value.records)) {
    return {
      records: value.records,
      total: value.total || 0,
      current: value.current || 1,
      size: value.size || 10
    }
  }
  const records = Array.isArray(value) ? value : []
  return {
    records,
    total: records.length,
    current: 1,
    size: records.length || 10
  }
}
