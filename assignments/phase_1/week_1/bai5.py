class BagOfWords:
    def __init__(self):
        self.vocab = {}

    def build_vocab(self, documents):
        self.vocab = {}
        idx = 0
        for doc in documents:
            tokens = doc.lower().split()
            for token in tokens:
                if token not in self.vocab:
                    self.vocab[token] = idx
                    idx += 1
        return self.vocab

    def transform(self, documents):
        vocab_size = len(self.vocab)
        matrix = []

        for doc in documents:
            vector = [0] * vocab_size
            tokens = doc.lower().split()

            for token in tokens:
                if token in self.vocab:
                    vector[self.vocab[token]] += 1
            matrix.append(vector)
        return matrix

if __name__ == "__main__":
    documents = ["NLP is fun", "I love NLP", "NLP NLP NLP"]

    bow = BagOfWords()
    bow.build_vocab(documents)
    result = bow.transform(documents)

    print(result)