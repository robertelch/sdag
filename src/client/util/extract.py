import json
import re
from functools import reduce
import re

class Token():
    chapter_tokens = ["ch", "c" , "chapter", "chapters", "chap", "chp",   "cha", "episode", "ep"]
    volume_tokens = ["vol", "volume", "v", "vo", "tome", "volu", "volum"]

    NON_ALPHANUMERIC_PATTERN = re.compile(r'[^A-Za-z0-9 ]+')
    NUMERIC_PATTERN = re.compile(r'^\d+(\.\d+)?(-\d+)?[a-zA-Z]*$')

    is_of_type = lambda text, token_list: Token.NON_ALPHANUMERIC_PATTERN.sub('', text) in token_list
    is_numeric = lambda text: bool(Token.NUMERIC_PATTERN.match(text))

    def __init__(self, token: str):
        text = token.strip()

        def get_token_type():
            if Token.is_numeric(text): return "NUMBER"
            elif Token.is_of_type(text, Token.chapter_tokens): return "CHAPTER"
            elif Token.is_of_type(text, Token.volume_tokens): return "VOLUME"
            else: return "TEXT"

        self.type = get_token_type()
        self.content = token

    def __repr__(self): return repr({"type": self.type, "content": self.content})
    def __hash__(self): return hash(self.content)

    @classmethod
    def get_num_priority(cls, tok1: 'Token', tok2: 'Token'):
        def get_priority(tok: str):
            pri = 1
            if "-" in tok: pri = 2
            if "." in tok: pri += 1
            if re.search(r'[a-zA-Z]+$', tok): pri = 1.5
            if tok.endswith(("rd","st","nd","th")): pri -= 1

            num_match = re.search(r'\d+', tok)
            num_value = int(num_match.group()) if num_match else None

            return pri, num_value

        pri1, num1 = get_priority(tok1.content)
        pri2, num2 = get_priority(tok2.content)

        if num1 is not None and num2 is not None:
            if num1 > num2: pri1 += 1
            elif num2 > num1: pri2 += 1

        return tok1 if pri1 >= pri2 else tok2


class Sentence():

    _leading_zeros = re.compile(r'\b0+(\d+(\.\d+)?)\b')
    _space_around_punct = re.compile(r'(?<!\d)([:;\-\–\—])|([:;\-\–\—])(?!\d)')
    _multi_whitespace = re.compile(r'\s+')
    _remove_parens_word_or_digit = re.compile(r'\(([A-Za-z]+|\d+)\)')
    _space_before_numbers = re.compile(r'(?<![\d\s\(\-:])(?<!\d\.)(\d+(?:\.\d+)?)')

    def __init__(self, text: str):
        self.sentence = text
        self.tokens = self._preprocess(self.sentence)

    def _preprocess(self, text: str):
        text = text.lower()
        text = text.strip()
        text = Sentence._space_around_punct.sub(r' \1\2', text)
        text = Sentence._multi_whitespace.sub(' ', text)
        text = Sentence._remove_parens_word_or_digit.sub('', text)
        text = Sentence._space_before_numbers.sub(r' \1', text)
        text = Sentence._leading_zeros.sub(r'\1', text)
        return [Token(tok) for tok in text.split()]

    def get_previous_token(self, index):
        if index <= 0 or index >= len(self.tokens):
            return None
        return self.tokens[index - 1]

    def get_next_token(self, index):
        if index < 0 or index >= len(self.tokens) - 1:
            return None
        return self.tokens[index + 1]

    def get_token(self, index):
        return self.tokens[index]

    @property
    def token_index(self):
        index = {}
        for i, token in enumerate(self.tokens):
            if token.type not in index:
                index[token.type] = []
            index[token.type].append(i)
        return index

    def __repr__(self):
        return f"Sentence(tokens={self.tokens})"


def get_ch_and_vol(text: str, titles: list[str]):

    for t in titles:
        t = t.replace("-"," ")
        text = re.sub(re.escape(t),"",text,flags=re.IGNORECASE)

    sent = Sentence(text)

    chapter = None
    volume = None

    afflicted_tokens = set()

    def process_tokens(token_type, token_attr_name):
        token_list = sent.token_index.get(token_type, [])
        if not token_list: return None
        if len(token_list) == 1: likely_idx = token_list[0]
        else: likely_idx = sorted(token_list, key=lambda x: getattr(Token, token_attr_name).index(re.sub(r'[^A-Za-z0-9 ]+', '', sent.get_token(x).content).strip()))[0]

        next_tok = sent.get_next_token(likely_idx)
        prev_tok = sent.get_previous_token(likely_idx)
        if next_tok and (prev_tok.content != "bonus" if prev_tok else True):
            afflicted_tokens.add(next_tok)
            afflicted_tokens.add(sent.get_token(likely_idx))
            if next_tok.type == "NUMBER":
                return next_tok
        return None

    chapter = process_tokens("CHAPTER", "chapter_tokens")
    volume = process_tokens("VOLUME", "volume_tokens")

    if not chapter and not volume and len(sent.token_index.get("NUMBER",[])) == 1:
        likely_idx = sent.token_index["NUMBER"][0]
        chapter = sent.get_token(likely_idx)
        if chapter: afflicted_tokens.add(chapter)

    if chapter == None and len(sent.token_index.get("NUMBER",[])) > 0:
        numbers = [to for i in sent.token_index.get("NUMBER",[]) if (to := sent.get_token(i)) not in afflicted_tokens]
        chapter = reduce(Token.get_num_priority, numbers) if numbers else None
        afflicted_tokens.add(chapter)

    if chapter == None: title = text
    for ato in afflicted_tokens:
        if ato: text = re.sub(re.escape(ato.content), '', text, flags=re.IGNORECASE)
    title = ti if not (ti := text.strip(" -:—–")) in titles else None

    return {
        "chapter": chapter.content if chapter else None,
        "volume": volume.content if volume else None,
        "title": title or None
    }

def get_ch_and_vol_batch(texts: list[str], titles: list[str]):
    return [get_ch_and_vol(t, titles) for t in texts]
