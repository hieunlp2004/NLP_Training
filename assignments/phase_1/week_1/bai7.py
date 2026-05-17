import math

class IDF:
    def compute_idf(self, documents: list[str]) -> dict:
        N = len(documents)
        if N == 0:
            return {}

        df_counts = {}
        
        for doc in documents:
            tokens = doc.lower().split()
            unique_tokens = set(tokens)
            
            for token in unique_tokens:
                df_counts[token] = df_counts.get(token, 0) + 1

        idf_dict = {}
        for token, df_t in df_counts.items():

            idf_dict[token] = math.log(N / df_t)
            
        return idf_dict

if __name__ == "__main__":
    documents = [
        "NLP is fun",
        "I love NLP",
        "NLP NLP NLP"
    ]

    calculator = IDF()
    idf_results = calculator.compute_idf(documents)

    print(f"Tổng số tài liệu (N): {len(documents)}")
    print("Điểm IDF cho từng từ:")
    for word, score in idf_results.items():
        print(f"  - {word}: {score:.4f}")