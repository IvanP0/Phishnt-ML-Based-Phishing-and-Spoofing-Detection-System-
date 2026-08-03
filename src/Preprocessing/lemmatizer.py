from nltk.stem import WordNetLemmatizer as wnl
from nltk import pos_tag
from nltk.corpus import wordnet

def get_wordnet_pos(tag: str) -> str:
    """
    Converts a Penn Treebank POS tag (from nltk.pos_tag) into
    the single-letter format WordNet's lemmatizer expects.
    """
    if tag.startswith('J'):
        return wordnet.ADJ
    elif tag.startswith('V'):
        return wordnet.VERB
    elif tag.startswith('N'):
        return wordnet.NOUN
    elif tag.startswith('R'):
        return wordnet.ADV
    else:
        return wordnet.NOUN  

    
lemmatizer = wnl()

token_list = ['dear', 'user', ',', 'detected', 'unusual', 'activity', 'account', '.', 'click', 'verify', 'identity', 'immediately', 'account', 'suspended', '.']

def lemmatize(tokens: list[str]) -> list[str]:
    """
    Reduces each token to its dictionary base form, using POS tagging
    to correctly lemmatize verbs, nouns, adjectives, and adverbs.
    """
    tagged = pos_tag(tokens)
    updated_list = []
    for token, tag in tagged:
        token_tagged = get_wordnet_pos(tag)
        lem = lemmatizer.lemmatize(token, pos=token_tagged)
        updated_list.append(lem)

    return updated_list

print(lemmatize(token_list))