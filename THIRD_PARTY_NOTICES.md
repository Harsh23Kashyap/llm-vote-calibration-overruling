# Third-party notices

## ThriftLLM repository (not redistributed)

- Source: https://github.com/kkhuang81/thriftLLM, commit abf5173f725d8f6a2979068a18c481fb7c2a1106
- License: none. The repository has no LICENSE file.
- Use here: its code ran unmodified for the baseline check, and its stored Overruling answers, labels and embeddings were the inputs to the extension. None of its files are in this release. src/thrift_calib.py reimplements the method from the paper (arXiv 2501.04901v4, Sections 2 and 3).

## Overruling dataset

- Origin: the CaseHOLD repository, https://github.com/reglab/casehold, Apache License 2.0. Its README credits Zheng, Guha et al., ICAIL 2021, and says Overruling is released with Casetext.
- No dataset file is in this release.

## Python packages

The locked environment (environment/uv.lock) installs numpy, pandas, scikit-learn, numba, tiktoken, tqdm, nltk, pytest and their dependencies. Each keeps its own license; DATA_AND_LICENSES.md lists the direct ones.

## Unslop

- Author: Damir Sokolovsky (@heydamir), https://heydamir.design/unslop
- Source: https://github.com/heydamir/unslop, commit 620163e
- License: Creative Commons Attribution 4.0 International (CC BY 4.0)
- Use here: the design review of website/ followed its passes, checklist and signs list (skills/unslop/SKILL.md and references/signs.md). The review is recorded in website/UNSLOP_REVIEW.md. No Unslop code, text or images are shipped in the site.

## Build tools for website/

Vite (MIT License) and TypeScript (Apache License 2.0) are development dependencies used to build website/dist/. The built JavaScript also carries Vite's short module preload helper, which Vite adds to every build (MIT License, copyright VoidZero Inc. and Vite contributors). Everything else in website/dist/ is this package's own HTML, CSS, JavaScript and data.json.
