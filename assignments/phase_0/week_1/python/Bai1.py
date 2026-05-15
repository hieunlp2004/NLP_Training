def word_frequency(documents):
    freq = {}
    for doc in documents:
        for word in doc.split():
            freq[word] = freq.get(word, 0) + 1
    return freq


n = int(input("Nhập số lượng câu: "))
documents = []

for i in range(n):
    doc = input(f"C{i+1}: ")
    documents.append(doc)

result = word_frequency(documents)
print("\n")

for word, count in result.items():
    print(f'"{word}": {count}')