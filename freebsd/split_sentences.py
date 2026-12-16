"""One sentence per line. Blank lines end a sentence; very short pieces join the next."""
import re, sys
out = []
for para in re.split(r'\n\s*\n', sys.stdin.read()):
    hold = ''
    for s in re.split(r'(?<=[.!?])\s+', ' '.join(para.split())):
        hold = (hold + ' ' + s).strip()
        if len(hold) >= 12 and not re.search(r'\b(Mr|Mrs|Ms|Dr|St|vs|etc|e\.g|i\.e)\.$', hold):
            out.append(hold); hold = ''
    if hold:
        out.append(hold)
print('\n'.join(out))
