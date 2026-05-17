import re

class WhitespaceTokenizer:

    def lowercase(self, text):
        return text.lower()

    def normalize_whitespace(self, text):
        return " ".join(text.split())

    def remove_punctuation(self, text):
        return re.sub(r'[^\w\s]', '', text)

    def tokenize(self, text, remove_punctuation=False):
        text = self.lowercase(text)
        text = self.normalize_whitespace(text)
        if remove_punctuation:
            text = self.remove_punctuation(text)
        
        tokens = text.split()
        return tokens

tokenizer = WhitespaceTokenizer()
text = "Hello world!,\nNLP is fun."

result = tokenizer.tokenize(text, remove_punctuation=True)
print(result)