class TF:
    def compute_tf(self, document: str) -> dict:
        tokens = document.lower().split()
        total_tokens = len(tokens)

        if total_tokens == 0:
            return {}

        counts = {}
        for token in tokens:
            counts[token] = counts.get(token, 0) + 1

        tf_dict = {token: count / total_tokens for token, count in counts.items()}
        
        return tf_dict

if __name__ == "__main__":
    document = "NLP NLP is fun"
    calculator = TF()
    tf_result = calculator.compute_tf(document)

    print(f"{document}")
    print(f"{tf_result}")