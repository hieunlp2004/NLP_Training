import re
import unicodedata

class VietnameseTextProcessor:
    VIETNAMESE_STOPWORDS = {
        'và', 'hoặc', 'của', 'để', 'cái', 'chiếc', 'những', 'là', 'cái', 
        'nó', 'anh', 'chị', 'tôi', 'bạn', 'ông', 'bà', 'không', 'có', 'được',
        'từ', 'tại', 'trên', 'dưới', 'trong', 'ngoài', 'giữa', 'với', 'mà',
        'thì', 'nếu', 'khi', 'khi nào', 'vì', 'nhưng', 'tuy', 'vậy', 'được',
        'làm', 'cho', 'hãy', 'ở', 'lúc', 'sau', 'trước', 'lại', 'cũng'
    }

    def sentence_tokenize(self, text):
        text = text.strip()
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        return sentences

    def word_tokenize(self, text):
        text = text.lower()
        tokens = re.findall(r'\b\w+\b', text)
        return tokens

    def remove_urls(self, text):
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        text = re.sub(url_pattern, '', text)
        www_pattern = r'www\.\S+'
        text = re.sub(www_pattern, '', text)
        return text

    def remove_html(self, text):
        html_pattern = r'<[^>]+>'
        text = re.sub(html_pattern, '', text)
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        return text

    def remove_emojis(self, text):
        emoji_pattern = "[\U0001F300-\U0001F9FF]|[\U0001F000-\U0001F02F]|[\U0001F0A0-\U0001F0FF]"
        text = re.sub(emoji_pattern, '', text)
        return text

    def remove_punctuation(self, text):
        text = re.sub(r'[^\w\s]', '', text, flags=re.UNICODE)
        return text

    def normalize_whitespace(self, text):
        text = text.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
        text = ' '.join(text.split())
        return text

    def remove_stopwords(self, tokens):
        filtered_tokens = [token for token in tokens if token.lower() not in self.VIETNAMESE_STOPWORDS]
        return filtered_tokens

    def preprocess(self, text, remove_stop=False):
        text = self.remove_html(text)
        text = self.remove_urls(text)
        text = self.remove_emojis(text)
        text = self.normalize_whitespace(text)
        text = self.remove_punctuation(text)
        tokens = self.word_tokenize(text)
        if remove_stop:
            tokens = self.remove_stopwords(tokens)
        return tokens

if __name__ == "__main__":
    processor = VietnameseTextProcessor()
    
    text_example1 = """<p>Hello!!!</p>
I am learning NLP 😄
Visit https://abc.com now!!!"""
    
    print("TÁCH CÂU:")
    sentences = processor.sentence_tokenize(text_example1)
    print(sentences)
    
    print("TIỀN XỬ LÝ - KHÔNG XÓA TỪ DỪNG:")
    tokens = processor.preprocess(text_example1, remove_stop=False)
    print(tokens)
    
    print("TIỀN XỬ LÝ - CÓ XÓA TỪ DỪNG:")
    tokens_no_stop = processor.preprocess(text_example1, remove_stop=True)
    print(tokens_no_stop)