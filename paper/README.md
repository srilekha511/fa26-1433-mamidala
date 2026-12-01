# Paper

`paper-latex.tex` is the paper and `references.bib` its bibliography. The preamble's result commands read every
number, table and figure from `output/`: `\stat{name}` inserts `output/name.txt`, `\tbl{name}{title}` inserts
`output/name.tex` and `\fig{name}{title}` inserts `output/name.pdf`. The scripts in `code/` write those files.

`bash run_all.sh` in the project root reruns the analyses and then builds `paper/paper.pdf`. To build only the
paper, from the project root:

```sh
(cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error -jobname=paper paper-latex.tex)
```
