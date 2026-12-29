# Chatbot Leon — Các kỹ thuật đã làm

File này ghi lại những kỹ thuật đã dùng khi xây chatbot trong `chat_bot.py`. Chatbot chạy trên terminal, gọi model qua API tương thích OpenAI của Groq, nhớ lịch sử hội thoại, stream câu trả lời, đếm token và quản lý context.

## 1. Môi trường ảo và biến môi trường

- Tạo virtual environment bằng `python3 -m venv venv` để tách thư viện của dự án khỏi Python hệ thống.
- Cất API key trong file `.env`, không ghi cứng trong code.
- Dùng `python-dotenv` để nạp `.env`, rồi lấy key bằng `os.getenv('GROQ_API_KEY')`.

```python
dotenv.load_dotenv()

self.llm = OpenAI(
    api_key=os.getenv('GROQ_API_KEY'),
    base_url='https://api.groq.com/openai/v1',
)
```

Lưu ý: `base_url` của Groq phải là `https://api.groq.com/openai/v1`. Thiếu `/openai` thì request gửi tới `/v1/chat/completions` và bị lỗi 404.

## 2. Gọi LLM bằng OpenAI SDK

Dùng thư viện `openai` nhưng trỏ `base_url` sang Groq. Model hiện tại: `openai/gpt-oss-20b`.

```python
response = self.llm.chat.completions.create(
    model='openai/gpt-oss-20b',
    messages=self.messages,
    temperature=0.75,
    stream=True,
)
```

Mỗi tin nhắn gửi lên API là một dict có `role` và `content`.

## 3. System prompt và vai trò tin nhắn

Ba vai trò chính trong chat:

| Role | Ý nghĩa |
| --- | --- |
| `system` | Dặn dò ban đầu: tên, tính cách, cách trả lời |
| `user` | Câu hỏi / tin nhắn của người dùng |
| `assistant` | Câu trả lời của chatbot |

System prompt hiện tại đặt tên bot là Leon, trợ lý của Cuong Nguyen.

## 4. Hội thoại nhiều lượt và bộ nhớ

`self.messages` lưu toàn bộ lịch sử chat. Mỗi lượt:

1. Thêm tin `user`
2. Gửi cả danh sách cho model
3. Thêm tin `assistant` sau khi nhận câu trả lời

Nhờ gửi lại lịch sử, bot nhớ những gì đã nói ở các lượt trước.

Vòng lặp chat chạy đến khi người dùng nhập `q`:

```python
while True:
    user_input = input('Ask me anythingz: (press q to quit) ').strip().lower()
    if user_input == 'q':
        break
    self.bot(user_input)
```

## 5. Streaming câu trả lời

Khi `stream=True`, API trả về từng mẩu nhỏ (`delta`) thay vì cả đoạn văn. Code gom các mẩu lại và in dần ra màn hình:

```python
response_text = ''
for chunk in response:
    if chunk.choices:
        delta = chunk.choices[0].delta.content
        if delta:
            print(delta, end='', flush=True)
            response_text += delta
            time.sleep(0.05)
```

- `response_text` gom câu trả lời hoàn chỉnh để lưu vào lịch sử.
- `end=''` giữ chữ trên cùng một dòng.
- `flush=True` đẩy chữ ra terminal ngay, tạo hiệu ứng gõ chữ.
- `time.sleep(0.05)` làm hiệu ứng hiện chữ chậm hơn, dễ nhìn hơn.

## 6. Temperature

`temperature=0.75` điều khiển mức độ sáng tạo của model:

- Gần `0`: trả lời ổn định, ít bất ngờ
- Cao hơn: câu trả lời đa dạng hơn, dễ sáng tạo hơn

`0.75` là mức trung bình, vừa đủ tự nhiên cho chatbot.

## 7. Đếm token bằng tiktoken

Trước khi gửi câu hỏi, chương trình đếm số token của input bằng encoding `cl100k_base`:

```python
encoding = tiktoken.get_encoding('cl100k_base')
token_count = len(encoding.encode(user_input))
if token_count > 10:
    print('Input too long, please shorten your message')
    continue
```

Token là đơn vị model dùng để đọc và tính phí. Giới hạn 10 token hiện chỉ để luyện tập, chưa phải giới hạn thực tế của model.

## 8. Theo dõi token usage và ước tính chi phí

Khi stream kết thúc, Groq gửi `chunk.usage`. Code cộng dồn:

- `prompt_tokens`: token đầu vào
- `completion_tokens`: token đầu ra
- `total_tokens`: tổng hai loại trên

Khi thoát chat, in lịch sử message và ước tính chi phí:

```python
cost = (self.total_input_tokens * 0.05 + self.total_output_tokens * 0.08) / 1_000_000
```

Giá đang dùng để tính thử: input `$0.05` / 1 triệu token, output `$0.08` / 1 triệu token. Kết quả dạng `2.773e-05` nghĩa là `0.00002773` đô la.

## 9. Tổ chức code bằng class

Toàn bộ chatbot được gom vào class `ChatBot`:

- `__init__`: tạo client, danh sách message, bộ đếm token
- `bot()`: gửi 1 lượt chat
- `chat()`: vòng lặp hỏi đáp
- `trim_messages()`: cắt lịch sử
- `summarize_messages()`: tóm tắt lịch sử
- `get_total_tokens()`: in thống kê khi thoát

Cách này thay cho biến global và dễ mở rộng hơn.

## 10. Quản lý context: trim messages

Lịch sử chat càng dài thì mỗi lần gọi API càng tốn token. `trim_messages()` giữ tin `system` và chỉ giữ `max_sentences` tin hội thoại mới nhất.

```python
trimmed_messages = other_messages[-max_sentences:]
self.messages = [*system_messages, *trimmed_messages]
```

Hiện hàm này đang bị comment trong `bot()`, nhường chỗ cho cách tóm tắt bên dưới.

## 11. Quản lý context: summarize messages

Mỗi 5 lượt chat, bot nhờ model tóm tắt 5 tin hội thoại cũ nhất, rồi thay chúng bằng một tin `system` chứa bản tóm tắt.

```python
early_messages, last_messages = other_messages[0:5], other_messages[5:]
```

Sau khi tóm tắt, lịch sử còn lại:

```
[system prompt] + [bản tóm tắt] + [các tin gần đây]
```

Khác với trim: trim xóa hẳn tin cũ; summarize nén tin cũ thành vài câu nên bot vẫn nhớ ý chính.

## 12. Luồng chạy hiện tại

```
main()
  -> tạo ChatBot
  -> chat()
       -> kiểm tra token input
       -> bot()
            -> thêm tin user
            -> gọi model (stream)
            -> in dần câu trả lời
            -> cộng token usage
            -> thêm tin assistant
            -> summarize nếu đủ 5 lượt
  -> get_total_tokens()
```

## Cách chạy

```bash
source venv/bin/activate
python chat_bot.py
```

Cần có `GROQ_API_KEY` trong `.env`. Nhập `q` để thoát.
