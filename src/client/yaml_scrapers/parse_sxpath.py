import time
from lark import Lark, Transformer, v_args
import cloudscraper
from XRM.lxml import Selector, StringList

grammar = r"""
    start: action ("/" action)*
    action: NAME ["(" params ")"]
    params: param ("," param)*
    param: STRING_DOUBLE -> string
         | STRING_SINGLE -> string
         | SIGNED_NUMBER -> number

    NAME: /[a-zA-Z_@&][\w@&]*/

    STRING_DOUBLE : "\"" ( /[^"\\]/ | "\\\"" )* "\""
    STRING_SINGLE : "'" ( /[^'\\]/ | "\\'" )* "'"

    %import common.SIGNED_NUMBER
    %import common.WS_INLINE
    %ignore WS_INLINE
"""

@v_args(inline=True)  # for cleaner Transformer methods
class ActionTransformer(Transformer):
    def start(self, first, *rest):
        return [first, *rest]

    def action(self, name, params=None):
        if params is None:
            params = []
        return (str(name), params)

    def params(self, *params):
        return list(params)

    def string(self, s):
        # Remove the quotes from the string
        return s[1:-1]

    def number(self, n):
        return int(n)

    def NAME(self, name):
        return str(name)

parser = Lark(grammar, parser='lalr', transformer=ActionTransformer())

def extract_segments(text_list, n: int, split_char: str = '/') -> str:
    res = []
    for text in text_list:
        segments = text.strip(split_char).split(split_char)
        res.append(split_char.join(segments[:n] if n > 0 else segments[n:]))
    return StringList(res)

def execute_sxpath(sxpath: str, selector: Selector):

    spl = sxpath.split("~")

    xpath = spl[0]
    spath = spl[1] if len(spl) == 2 else None


    obj = selector.xpath(xpath)
    if not spath:
        return obj
    else:

        parsed = parser.parse(spath)

        resolver = {
            "split": lambda l, x: l.split(x),
            "split_and_index": lambda l, x, y: l.split_and_index(x, y),
            "extract_segments": extract_segments
        }

        if parsed[0][0] == "text":
            strlist = obj.text()
        else:
            strlist = obj.get_attribute(parsed[0][0].replace("@",""))

        for action in parsed[1:]:
            strlist = resolver[action[0]](strlist, *action[1])
        strlist = strlist.clean().strip().as_list()
        return strlist