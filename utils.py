titles = set()
isbns = set()

def is_new_book(isbn, title):
    if isbn in isbns or title in titles:
        return False
    return True

def add_book(isbn, title):
    titles.add(title)
    isbns.add(isbn)