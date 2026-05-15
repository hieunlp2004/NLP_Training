def text_chunking(tokens, chunk_size, overlap):
    if overlap >= chunk_size:
        raise ValueError("overlap phải nhỏ hơn chunk_size")
    
    result = []
    step = chunk_size - overlap

    for i in range(0, len(tokens), step):
        chunk = tokens[i:i + chunk_size]
        if len(chunk) == chunk_size:
            result.append(chunk)

    return result

tokens = input("Nhập tokens (cách nhau bởi dấu cách): ").split()
chunk_size = int(input("Nhập chunk_size: "))
overlap = int(input("Nhập overlap: "))


chunks = text_chunking(tokens, chunk_size, overlap)

print("\n")
print(chunks)