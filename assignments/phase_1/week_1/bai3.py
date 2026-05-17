import numpy as np

class OneHotEncoder:
    def __init__(self):
        self.vocab = {}
        self.reverse_vocab = {}
    
    def build_vocab(self, sentences):
        self.vocab = {}
        idx = 0
        
        for sentence in sentences:
            tokens = sentence.lower().split()
            for token in tokens:
                if token not in self.vocab:
                    self.vocab[token] = idx
                    idx += 1
        
        self.reverse_vocab = {v: k for k, v in self.vocab.items()}
    
    def get_one_hot(self, token):
        if token not in self.vocab:
            raise ValueError(f"Token '{token}' not in vocabulary")
        
        idx = self.vocab[token]
        one_hot = np.zeros(len(self.vocab))
        one_hot[idx] = 1

        return one_hot
    

if __name__ == "__main__":
    sentences = [
        "I love NLP",
        "NLP is fun"
    ]

    encoder = OneHotEncoder()

    encoder.build_vocab(sentences)

    words_to_encode = ["love", "nlp", "is"]
    for word in words_to_encode:
        one_hot = encoder.get_one_hot(word)
        print(f"'{word}' -> {one_hot}")
