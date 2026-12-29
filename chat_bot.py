import dotenv
import os
import time
from openai import OpenAI
import tiktoken


dotenv.load_dotenv()

class ChatBot:
    def __init__(self):
        self.llm = OpenAI(
            api_key=os.getenv('GROQ_API_KEY'),
            base_url='https://api.groq.com/openai/v1',
        )

        self.messages = [{
            'role': 'system',
            'content': '''You are a chat bot of Cuong Nguyen, and your name is Leon. You are a helpful assistant. Introduce your self in a friendly and engaging way.''',
        }]

        self.total_tokens = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0

        self.interaction_count = 0
    
    def trim_messages(self, max_sentences = 4):
        if(len(self.messages) < max_sentences):
            return
        
        system_messages = [m for m in self.messages if m['role'] == 'system']
        other_messages = [m for m in self.messages if m['role'] != 'system']

        trimmed_messages = other_messages[-max_sentences:]

        self.messages = [*system_messages, *trimmed_messages]

    
    def summarize_messages(self):
        if self.interaction_count % 5 != 0:
            return

        system_messages = [m for m in self.messages if m['role'] == 'system']
        other_messages = [m for m in self.messages if m['role'] != 'system']

        early_messages, last_messages = (other_messages[0:5], other_messages[5:])

        response = self.llm.chat.completions.create(
                model='openai/gpt-oss-20b',
                messages=[{
                    'role': 'system',
                    'content': 'Summarize the following messages in a concise and informative way.'
                }, *early_messages]
            )
        
        summarized_message = {
            'role': 'system',
            'content': f'''This is the summary of 5 early message: {response.choices[0].message.content}'''
        }


        self.messages = [*system_messages, summarized_message, *last_messages]
        


    def bot(self,message):
        self.interaction_count += 1
        self.messages.append({
                'role': 'user',
                'content': message
            })
        response = self.llm.chat.completions.create(
                model='openai/gpt-oss-20b',
                messages=self.messages,
                temperature=0.75,
                stream=True
            )
        response_text = ''
        for chunk in response:
            if chunk.choices:
                delta = chunk.choices[0].delta.content
                if delta:
                    print(delta, end='', flush=True)
                    response_text += delta
                    time.sleep(0.05)
        
            if chunk.usage:
                self.total_tokens += chunk.usage.total_tokens
                self.total_input_tokens += chunk.usage.prompt_tokens
                self.total_output_tokens += chunk.usage.completion_tokens

        # response_text = response.choices[0].message.content

        # self.total_tokens += response.usage.total_tokens
        # self.total_input_tokens += response.usage.prompt_tokens
        # self.total_output_tokens += response.usage.completion_tokens

        print()

        self.messages.append({
                'role': 'assistant',
                'content': response_text
            })

        # self.trim_messages()
        self.summarize_messages()

        # return response_text

    def chat(self):
            encoding = tiktoken.get_encoding('cl100k_base')
            while True:

                user_input = input('Ask me anythingz: (press q to quit) ').strip().lower()

                if user_input == 'q':
                    print('Goodbye!')
                    break
                # print(encoding.encode(user_input))
                # print(len(encoding.encode(user_input)))
                token_count = len(encoding.encode(user_input))
                if(token_count > 10):
                    print('Input too long, please shorten your message')
                    continue
                self.bot(user_input)
                # bot_answer = self.bot(user_input)
                # print(bot_answer)
    
    def get_total_tokens(self):
        for message in self.messages:
            print(message)
            print('--------------------------------')
        print(f'Total tokens: {self.total_tokens}')
        print(f'$ {(self.total_input_tokens * 0.05 + self.total_output_tokens * 0.08)/ 1_000_000}')




def main():
    chat_bot = ChatBot()

    chat_bot.chat()

    chat_bot.get_total_tokens()


if __name__ == "__main__":
    main()