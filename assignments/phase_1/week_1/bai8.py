from bai6 import TF
from bai7 import IDF

class TFIDFCalculator(TF, IDF):
    def fit_transform(self, documents: list[str]):

        idf_scores = self.compute_idf(documents)

        vocabulary = sorted(idf_scores.keys())
        vocab_mapping = {word: i for i, word in enumerate(vocabulary)}
        
        tfidf_matrix = []
        for doc in documents:
            tf_scores = self.compute_tf(doc)
            
            vector = [0.0] * len(vocabulary)
            for word, tf_val in tf_scores.items():
                if word in vocab_mapping:
                    idx = vocab_mapping[word]
                    # TF-IDF = TF * IDF
                    vector[idx] = tf_val * idf_scores[word]
            
            tfidf_matrix.append(vector)
            
        return tfidf_matrix, vocab_mapping

if __name__ == "__main__":
    documents = [
        "I love NLP",
        "NLP is fun",
        "I love machine learning"
    ]

    calculator = TFIDFCalculator()
    matrix, vocab = calculator.fit_transform(documents)

    print("Vocabulary Mapping:")
    print(vocab)
    print("\nTF-IDF Matrix:")
    for row in matrix:
        print([round(val, 4) for val in row])