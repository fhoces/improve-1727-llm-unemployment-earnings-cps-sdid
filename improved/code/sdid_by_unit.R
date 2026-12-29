# Step 3: one synthetic difference-in-differences estimate per treated occupation (frozen choice C11).
# Usage: Rscript sdid_by_unit.R <panel.csv> <groups.csv> <first post month YYYY-MM> <out.csv>
# panel.csv: occ2010, ym, y, n.  groups.csv: occ2010, treated (0/1).
suppressPackageStartupMessages({library(synthdid); library(data.table)})
a <- commandArgs(trailingOnly = TRUE)
if (length(a) != 4) stop("usage: Rscript sdid_by_unit.R panel.csv groups.csv YYYY-MM out.csv")
p <- fread(a[1], colClasses = list(character = c("occ2010", "ym")))
g <- fread(a[2], colClasses = list(character = "occ2010"))
post0 <- a[3]
p <- merge(p, g, by = "occ2010")
months <- sort(unique(p$ym))
Ywide <- dcast(p, occ2010 ~ ym, value.var = "y")
Nwide <- dcast(p, occ2010 ~ ym, value.var = "n")
occ <- Ywide$occ2010
Y <- as.matrix(Ywide[, -1, with = FALSE]); rownames(Y) <- occ
Nn <- as.matrix(Nwide[, -1, with = FALSE]); rownames(Nn) <- occ
Y <- Y[, months, drop = FALSE]; Nn <- Nn[, months, drop = FALSE]
tr <- g$occ2010[g$treated == 1 & g$occ2010 %in% occ]
co <- g$occ2010[g$treated == 0 & g$occ2010 %in% occ]
res <- vector("list", length(tr))
for (k in seq_along(tr)) {
  u <- tr[k]
  obs <- months[!is.na(Y[u, ])]
  pre <- obs[obs < post0]; pst <- obs[obs >= post0]
  cols <- c(pre, pst)
  ok <- co[rowSums(is.na(Y[co, cols, drop = FALSE])) == 0]
  est <- NA_real_
  if (length(pre) >= 1 && length(pst) >= 1 && length(ok) >= 2) {
    M <- rbind(Y[ok, cols, drop = FALSE], Y[u, cols, drop = FALSE])
    est <- as.numeric(synthdid_estimate(M, length(ok), length(pre)))
  }
  res[[k]] <- data.table(occ2010 = u, estimate = est, n_pre = length(pre), n_post = length(pst),
                         n_donors = length(ok), n_obs = sum(Nn[u, cols]))
  if (k %% 25 == 0) message(sprintf("%d of %d treated occupations done", k, length(tr)))
}
fwrite(rbindlist(res), a[4])
