
import re
import math
import sys
from pathlib import Path
from collections import Counter


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "to", "of", "and", "or",
    "in", "on", "for", "my", "i", "me", "you", "your", "we", "our",
    "it", "this", "that", "do", "does", "what", "how", "can", "with",
    "be", "if", "at", "by", "from"
}


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in words if word not in STOPWORDS]


def load_chunks(docs_dir="docs"):
    chunks = []
    folder = Path(docs_dir)

    for file_path in sorted(folder.glob("*.md")):
        text = file_path.read_text(encoding="utf-8")
        blocks = re.split(r"\n\s*\n", text)

        chunk_number = 0

        for block in blocks:
            block = block.strip()

            if not block or block.startswith("#"):
                continue

            chunk_number += 1

            chunks.append({
                "id": f"{file_path.name}#{chunk_number}",
                "source": file_path.name,
                "text": block
            })

    return chunks


class PolicySearch:

    def __init__(self, docs_dir="docs"):
        self.chunks = load_chunks(docs_dir)

    def search(self, query, k=3):
        query_words = set(tokenize(query))

        if not query_words or not self.chunks or k <= 0:
            return []

        chunk_words = [
            tokenize(chunk["text"]) for chunk in self.chunks
        ]

        total_chunks = len(self.chunks)
        lengths = [len(words) for words in chunk_words]

        average_length = sum(lengths) / total_chunks

        if average_length == 0:
            return []

        document_frequency = Counter()

        for words in chunk_words:
            document_frequency.update(set(words))

        results = []

        for index, chunk in enumerate(self.chunks):
            words = chunk_words[index]
            word_counts = Counter(words)

            document_length = lengths[index]
            score = 0.0

            for word in query_words:
                tf = word_counts[word]

                if tf == 0:
                    continue

                df = document_frequency[word]

                idf = math.log(
                    1 + (total_chunks - df + 0.5) / (df + 0.5)
                )

                k1 = 1.5
                b = 0.75

                denominator = tf + k1 * (
                    1 - b + b * document_length / average_length
                )

                score += idf * tf * (k1 + 1) / denominator

            if score > 0:
                results.append({
                    "id": chunk["id"],
                    "source": chunk["source"],
                    "text": chunk["text"],
                    "score": round(score, 3)
                })

        results.sort(key=lambda item: (-item["score"], item["id"]))

        return results[:k]


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        print('Usage: python rag.py "<question>"', file=sys.stderr)
        return 1

    question = " ".join(argv)
    searcher = PolicySearch()

    results = searcher.search(question)

    for result in results:
        print(
            f'{result["score"]:.3f} '
            f'{result["id"]} '
            f'{result["text"][:70]}'
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
