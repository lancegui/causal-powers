# render R package manuals to text, used as context filler by the hidden-choice p30 cells
# usage, from evals/field/hidden-choice/preamble-files/docs/reference: Rscript ../../../gen_reference.R (keeps fixest, dplyr)
for (p in c("fixest","ggplot2","dplyr","tidyr","data.table")) {
  if (!requireNamespace(p, quietly=TRUE)) { cat(p, "missing\n"); next }
  db <- tools::Rd_db(p); out <- file(paste0(p, "_reference.txt"), "w")
  for (n in sort(names(db))) {
    x <- capture.output(tools::Rd2txt(db[[n]], out = stdout(), options = list(underline_titles = FALSE)))
    writeLines(c(paste0("==== ", sub(".Rd", "", n, fixed = TRUE), " ===="), x, ""), out)
  }
  close(out)
}
