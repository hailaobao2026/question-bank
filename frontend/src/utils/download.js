export function downloadBlob(response, fallbackName) {
  const blob = response.data
  const disposition = response.headers && response.headers['content-disposition']
  const fileName = parseFileName(disposition) || fallbackName
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = fileName
  link.click()
  URL.revokeObjectURL(link.href)
}

function parseFileName(disposition) {
  if (!disposition) return ''
  const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/i)
  if (utf8Match) return decodeURIComponent(utf8Match[1])
  const normalMatch = disposition.match(/filename="?([^";]+)"?/i)
  return normalMatch ? normalMatch[1] : ''
}
