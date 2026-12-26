const FORMATS = { paperback: 'Taschenbuch', hardcover: 'Hardcover', ebook: 'E-Book' }

export function FormatOptions() {
  return Object.entries(FORMATS).map(([value, name]) =>
    <option key={value} value={value}>{name}</option>,
  )
}

export default function EditionOptions({ editions }) {
  return editions.map((edition) => (
    <option key={edition.id} value={edition.id}>
      {FORMATS[edition.format]} · {edition.page_count} Seiten
    </option>
  ))
}
