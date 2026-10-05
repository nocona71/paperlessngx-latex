module = "paperlessngx"

sourcefiledir = "tex"
docfiledir = "doc"
testfiledir = "testfiles"
supportdir = "support"

sourcefiles = { "paperlessngx.sty" }
installfiles = { "paperlessngx.sty" }
typesetfiles = { "paperlessngx-doc.tex" }
docfiles = { "examples/*.tex" }
tdsdirs = { ["support/texmf"] = "" }

checkengines = { "pdftex", "luatex", "xetex" }
checkruns = 1

textfiles = {
  "README.md",
  "CHANGELOG.md",
  "LICENSE"
}
