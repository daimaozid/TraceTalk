# finalproject/TraceTalk.py

# Common words to ignore
g_ignoreWords = []

# Open ignore_words.txt
with open("ignore_words.txt") as ignoreFile:
    for word in ignoreFile:
        g_ignoreWords.append(word.strip())

g_ignoreWords = set(g_ignoreWords)

# print(g_ignoreWords)

# Open training corpus file
