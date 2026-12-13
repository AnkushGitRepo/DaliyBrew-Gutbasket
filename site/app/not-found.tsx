import Link from "next/link";

export default function NotFound() {
  return (
    <main className="notfound">
      <h1>That page is not on the shelf</h1>
      <Link href="/">See all products</Link>
    </main>
  );
}
