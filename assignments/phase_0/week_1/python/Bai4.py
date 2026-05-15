import random
import time

def call_api(url):
    r = random.random()

    if r < 0.5:
        raise TimeoutError("Timeout")

    else:
        return {"status": 200, "data": "OK"}

def retry_call_api(url, max_retries=3, base_delay=1, backoff=2):
    attempt = 0
    while attempt < max_retries:
        try:
            # Attempt to call the API
            return call_api(url)
        except (TimeoutError, ConnectionError) as e:
            attempt += 1
            if attempt >= max_retries:
                print(f"Max retries reached. Last error: {e}")
                raise
            delay = base_delay * (backoff ** (attempt - 1))
            print(f"Retry {attempt}/{max_retries} after {delay:.2f} seconds due to {e}")
            time.sleep(delay)

# Example usage
if __name__ == "__main__":
    try:
        response = retry_call_api("http://example.com", max_retries=5, base_delay=1, backoff=2)
        print("API Response:", response)
    except Exception as e:
        print("Failed to call API:", e)