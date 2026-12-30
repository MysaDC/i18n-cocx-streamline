from pathlib import Path as P
import json,re,csv,collections
lexer=re.compile(r"""//[^\n\r]*|/\*[\s\S]*?\*/|"(?:[^"\\\n\r]|\\[\s\S])*"|'(?:[^'\\\n\r]|\\[\s\S])*' """,re.X)
esc=re.compile(r'\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|\r?\n|.)')
def decode(m):
 a=m[1]
 if len(a)>1 and a[0] in 'xu':return chr(int(a[1:],16))
 return {'n':'\n','r':'\r','t':'\t','b':'\b','f':'\f','\n':'','\r\n':''}.get(a,a)
def read(s):
 for m in lexer.finditer(s):
  if m[0][0]=='/': continue
  t=' '.join(esc.sub(decode,m[0][1:-1]).split())
  if not re.search('[a-zA-Z]',t) or re.fullmatch(r'(?i)(?:https?://\S+|[A-Z_0-9]+_[A-Z0-9_]+|\S+\.(png|jpg|gif|as|swf|xml))',t):continue
  yield t,m.start(),m.end()
def group(f,g=''):
 k=f.split('/')[2]
 if g=='01':return 'p0'
 if k.startswith('Item'):return 'item'
 if k.startswith(('Perk','IMutationPerk','StatusEffect')):return 'perk'
 if '/Scenes/Combat/' in f:return 'combat'
 if k in ['Transformations','BodyParts','Races','IMutations','GeneticMemories','MutationsLib.as','Races.as','Race.as','Appearance.as','PlayerAppearance.as']:return 'trans'
 return 'core'
