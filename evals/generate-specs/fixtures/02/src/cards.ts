type Box = { label: string, code: string }

export function cards(boxes: Box[]) {
  return boxes.map(({label, code}) => ({label, code}))
}

export const emptyText = '无数据'
