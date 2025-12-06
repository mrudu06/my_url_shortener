from flask import Flask, render_template, request, redirect
import string
from urllib.parse import urlparse


try:
    import redis
    r = redis.Redis(host='localhost', port=6379, decode_responses=True)
    USING_REDIS = True
    print("✅ Connected to Redis!")
except:
    USING_REDIS = False
    print("⚠️ Redis not found. Using a simple dictionary for storage instead (Beginner Mode).")

app = Flask(__name__)

BASE62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(num):
    """Converts a number (counter) into a Base62 string"""
    if num == 0:
        return BASE62[0]
    arr = []
    base = len(BASE62)
    while num:
        num, rem = divmod(num, base)
        arr.append(BASE62[rem])
    arr.reverse()
    return ''.join(arr)


memory_db = {}

def get_next_counter():
    if USING_REDIS:
        return r.incr('global_url_counter')
    else:
        try:
            with open("counter.txt", "r") as f:
                count = int(f.read())
        except FileNotFoundError:
            count = 0
        
        count += 1
        with open("counter.txt", "w") as f:
            f.write(str(count))
        return count

def save_url(short_id, original_url):
    """Saves the link mapping"""
    if USING_REDIS:
        r.set(short_id, original_url)
    else:
        memory_db[short_id] = original_url

def get_url(short_id):
    """Retrieves the original URL"""
    if USING_REDIS:
        return r.get(short_id)
    else:
        return memory_db.get(short_id)

def normalize_url(url):
    """Ensures URL has http/https scheme"""
    url = url.strip()
    if not url:
        raise ValueError("Empty URL")
    
    if not urlparse(url).scheme:
        url = 'http://' + url
    
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        raise ValueError("Invalid URL scheme. Only http and https are allowed.")
    
    return url

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        original_url = request.form['url']
        
        try:
            original_url = normalize_url(original_url)
        except ValueError as e:
            return render_template('index.html', error=str(e))
        
        counter_id = get_next_counter()
        short_id = encode(counter_id)
        save_url(short_id, original_url)
        
        short_url = request.host_url + short_id
        return render_template('index.html', short_url=short_url)
    
    return render_template('index.html')

@app.route('/<short_id>')
def redirect_to_url(short_id):
    original_url = get_url(short_id)
    if original_url:
        return redirect(original_url)
    else:
        return "Error: Link not found", 404

if __name__ == '__main__':
    app.run(debug=True)
