export default function BookOptions({ books }) {
  return books.map((book) => <option key={book.id} value={book.id}>{book.title}</option>)
}
