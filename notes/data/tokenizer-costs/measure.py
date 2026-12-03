#!/usr/bin/env python3
"""Count tokens for the same sentences in English and 11 Indian-language forms.

Setup:
    python3 -m venv venv
    ./venv/bin/pip install tiktoken tokenizers transformers sentencepiece protobuf
    ./venv/bin/python measure.py            # prints tables, writes results.json

Reads sentences.json from the same folder. The two OpenAI encodings come from
tiktoken. The others are downloaded from the Hugging Face hub and need no
login; any that fail to load are reported and skipped.
"""
import json
import sys
import unicodedata
from pathlib import Path

import tiktoken

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "sentences.json").read_text(encoding="utf-8"))

# name -> hub repo. Each of these downloaded with no login on 3 Dec 2026.
# Left out on purpose: google/gemma-* and meta-llama/* (gated, need a Hugging
# Face login), ai4bharat/IndicBART (expects every script converted to
# Devanagari first) and ai4bharat/IndicBERTv2 (normalises text, so it is lossy).
HF_TOKENIZERS = {
    "gpt-oss (o200k_harmony)": "openai/gpt-oss-20b",
    "Phi-4": "microsoft/phi-4",
    "Qwen2.5": "Qwen/Qwen2.5-7B-Instruct",
    "DeepSeek-V3": "deepseek-ai/DeepSeek-V3",
    "Mistral-7B v0.1": "mistralai/Mistral-7B-v0.1",
    "Mistral-Nemo (Tekken)": "mistralai/Mistral-Nemo-Instruct-2407",
    "Sarvam-M": "sarvamai/sarvam-m",
    "Sarvam-1": "sarvamai/sarvam-1",
}

# Unicode blocks, for counting how much of each vocabulary a script gets.
BLOCKS = {
    "Devanagari": (0x0900, 0x097F), "Bengali": (0x0980, 0x09FF),
    "Gurmukhi": (0x0A00, 0x0A7F), "Gujarati": (0x0A80, 0x0AFF),
    "Tamil": (0x0B80, 0x0BFF), "Telugu": (0x0C00, 0x0C7F),
    "Kannada": (0x0C80, 0x0CFF), "Malayalam": (0x0D00, 0x0D7F),
    "Arabic": (0x0600, 0x06FF),
}

# The reply used for the worked cost and latency example in the note.
REPLY_IDS = (9, 10, 11)


def vocab_by_script(enc):
    """Count vocabulary entries that decode to text containing a script's letters."""
    counts = dict.fromkeys(BLOCKS, 0)
    total = 0
    for tid in range(enc.n_vocab):
        try:
            raw = enc.decode_single_token_bytes(tid)
        except KeyError:
            continue
        total += 1
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue  # a fragment of a character, not whole characters
        for name, (lo, hi) in BLOCKS.items():
            if any(lo <= ord(c) <= hi for c in text):
                counts[name] += 1
    counts["_total"] = total
    return counts


def load_tokenizers():
    toks, skipped = {}, {}
    for name in ("cl100k_base", "o200k_base"):
        enc = tiktoken.get_encoding(name)
        toks[name] = (lambda s, e=enc: e.encode(s))
    try:
        from transformers import AutoTokenizer
    except Exception as exc:  # transformers not installed
        return toks, {"(all Hugging Face tokenizers)": repr(exc)}
    for name, repo in HF_TOKENIZERS.items():
        try:
            t = AutoTokenizer.from_pretrained(repo)
            toks[name] = (lambda s, t=t: t.encode(s, add_special_tokens=False))
        except Exception as exc:
            skipped[name] = f"{repo}: {type(exc).__name__}: {str(exc).splitlines()[0][:140]}"
    return toks, skipped


def text_stats(texts):
    chars = sum(len(t) for t in texts)                      # Unicode code points
    nbytes = sum(len(t.encode("utf-8")) for t in texts)     # UTF-8 bytes
    words = sum(len(t.split()) for t in texts)
    marks = sum(1 for t in texts for c in t if unicodedata.category(c) in ("Mn", "Mc"))
    return {"chars": chars, "bytes": nbytes, "words": words,
            "bytes_per_char": nbytes / chars, "combining_marks": marks}


def main():
    toks, skipped = load_tokenizers()
    langs = DATA["languages"]
    out = {"tiktoken_version": tiktoken.__version__, "skipped": skipped,
           "headline": {}, "corpus": {}, "per_sentence": {}}

    # 1. the single sentence from the original post
    print("== Headline sentence ==")
    for lang in ("en", "hi", "te"):
        variants = DATA["headline"][lang]
        for i, text in enumerate(variants):
            row = {"text": text, "chars": len(text), "bytes": len(text.encode("utf-8"))}
            for name in ("cl100k_base", "o200k_base"):
                row[name] = len(toks[name](text))
            out["headline"][f"{lang}_{i + 1}"] = row
            print(f"{lang}_{i + 1:<2} chars={row['chars']:>3} bytes={row['bytes']:>3} "
                  f"cl100k={row['cl100k_base']:>3} o200k={row['o200k_base']:>3}  {text}")

    # 2. the 20-sentence parallel set
    per_lang_text = {l: [s[l] for s in DATA["sentences"]] for l in langs}
    stats = {l: text_stats(t) for l, t in per_lang_text.items()}
    for name, encode in toks.items():
        totals = {l: sum(len(encode(t)) for t in per_lang_text[l]) for l in langs}
        out["per_sentence"][name] = {l: [len(encode(t)) for t in per_lang_text[l]] for l in langs}
        out["corpus"][name] = {
            l: {"tokens": totals[l],
                "ratio_to_english": totals[l] / totals["en"],
                "tokens_per_char": totals[l] / stats[l]["chars"],
                "bytes_per_token": stats[l]["bytes"] / totals[l],
                "tokens_per_word": totals[l] / stats[l]["words"]}
            for l in langs}
    out["text_stats"] = stats

    print(f"\n== Text statistics ({len(DATA['sentences'])} sentences) ==")
    print(f"{'language':<11}{'script':<14}{'words':>6}{'chars':>7}{'bytes':>7}{'bytes/char':>11}{'marks':>7}")
    for l, meta in langs.items():
        s = stats[l]
        print(f"{meta['name']:<11}{meta['script']:<14}{s['words']:>6}{s['chars']:>7}{s['bytes']:>7}"
              f"{s['bytes_per_char']:>11.2f}{s['combining_marks']:>7}")

    for name in toks:
        print(f"\n== {name} ==")
        print(f"{'language':<11}{'tokens':>7}{'x English':>10}{'tok/char':>9}{'bytes/tok':>10}{'tok/word':>9}")
        for l, meta in langs.items():
            r = out["corpus"][name][l]
            print(f"{meta['name']:<11}{r['tokens']:>7}{r['ratio_to_english']:>10.2f}"
                  f"{r['tokens_per_char']:>9.2f}{r['bytes_per_token']:>10.2f}{r['tokens_per_word']:>9.2f}")

    if skipped:
        print("\n== Skipped ==")
        for k, v in skipped.items():
            print(f"{k}: {v}")

    # 3. one concrete reply (sentences 9-11), used for the cost arithmetic
    print(f"\n== Reply = sentences {REPLY_IDS} ==")
    out["reply"] = {}
    for name in ("cl100k_base", "o200k_base"):
        per = out["per_sentence"][name]
        out["reply"][name] = {l: sum(per[l][i - 1] for i in REPLY_IDS) for l in langs}
        print(name, out["reply"][name])

    # 4. how much of each vocabulary is whole Indic-script text
    print("\n== Vocabulary entries containing each script ==")
    out["vocab"] = {}
    for name in ("cl100k_base", "o200k_base"):
        out["vocab"][name] = vocab_by_script(tiktoken.get_encoding(name))
        print(name, out["vocab"][name])

    # 5. how one word breaks up
    print("\n== One word, piece by piece ==")
    out["pieces"] = {}
    for word in ("customers", "ग्राहकों", "కస్టమర్లతో"):
        out["pieces"][word] = {}
        for name in ("cl100k_base", "o200k_base"):
            enc = tiktoken.get_encoding(name)
            pieces = [enc.decode_single_token_bytes(t) for t in enc.encode(word)]
            out["pieces"][word][name] = [p.hex(" ") for p in pieces]
            print(f"{word}  {name}: {len(pieces)} tokens, byte lengths {[len(p) for p in pieces]}")

    # 6. the regex that cuts text into chunks before any merging happens.
    #    Merges never cross a chunk boundary, so the chunking sets a floor.
    import regex
    print("\n== Pre-tokenisation chunks ==")
    out["chunks"] = {}
    for name in ("cl100k_base", "o200k_base"):
        pat = tiktoken.get_encoding(name)._pat_str
        out["chunks"][name] = {"pattern": pat}
        for word in ("ग्राहकों", "కస్టమర్లతో"):
            chunks = regex.findall(pat, word)
            out["chunks"][name][word] = chunks
            print(f"{name}  {word}: {len(chunks)} chunks {chunks}")
        n = sum(len(regex.findall(pat, t)) for l in langs for t in per_lang_text[l] if l == "hi")
        print(f"{name}  Hindi set: {n} chunks for {stats['hi']['words']} words")
        out["chunks"][name]["hindi_set_chunks"] = n

    (HERE / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nwrote {HERE / 'results.json'}")


if __name__ == "__main__":
    sys.exit(main())
