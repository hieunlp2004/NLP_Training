from bai3 import OneHotEncoder

class SentenceOneHotEncoder(OneHotEncoder):    
    def encode_sentence(self, sentence):

        tokens = sentence.lower().split()
        
        try:
            return [self.get_one_hot(token).astype(int).tolist() for token in tokens]
        except ValueError as e:
            print(f"Lỗi: {e}")
            return []

if __name__ == "__main__":
    sentences = ["I love NLP", "NLP is fun"]

    encoder = SentenceOneHotEncoder()
    encoder.build_vocab(sentences)

    test_sentence = "I love NLP"
    result = encoder.encode_sentence(test_sentence)
    
    print(f"'{test_sentence}'")
    print(result)
