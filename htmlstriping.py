import re
from html import unescape
from html.parser import HTMLParser
class StripHtml(HTMLParser):
    def __init__(self):
        super().__init__()
        self.arr = []
    def handle_starttag(self, tag, attrs):
        if tag in ["br", "p", "div"]:
            self.arr.append("\n")

    def handle_data(self, d):
        self.arr.append(d)

    def get_text(self):
        return unescape("".join(self.arr))
def cleantext(txt):
    if txt is None:
        return ""
    s = str(txt)
    parser = StripHtml()
    parser.feed(s)
    s = parser.get_text()
    s = re.sub(r">>\d+", "", s)
    s = re.sub(r"^>\s*", "", s, flags=re.MULTILINE)
    s = re.sub(r"\n+", "\n", s)
    return s.strip()
