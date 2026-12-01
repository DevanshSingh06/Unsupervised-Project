# Track A — Exploratory all-corpus clustering

**Scope:** Exploratory only. This track does not claim held-out generalization.
Human labels and source provenance are used only for post-hoc diagnostics.

## full_807

- Rows: **807**

| Representation | Metric | k | silhouette | CH | DB | NMI source | ARI source | purity source |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| word_tf_idf | cosine | 3 | 0.0224 | 16.9656 | 5.3925 | 0.4572 | 0.4779 | 0.6828 |
| word_tf_idf | cosine | 5 | 0.0257 | 12.6216 | 6.4133 | 0.4878 | 0.3465 | 0.7522 |
| word_tf_idf | cosine | 8 | 0.0281 | 9.5312 | 6.1685 | 0.4387 | 0.1713 | 0.7385 |
| word_tf_idf | cosine | 12 | 0.0250 | 7.5767 | 5.5589 | 0.4540 | 0.1247 | 0.7732 |
| word_tf_idf | euclidean_l2_svd | 3 | 0.0429 | 40.1048 | 3.0732 | 0.4247 | 0.4090 | 0.6828 |
| word_tf_idf | euclidean_l2_svd | 5 | 0.0573 | 30.6285 | 3.8336 | 0.4959 | 0.3964 | 0.7509 |
| word_tf_idf | euclidean_l2_svd | 8 | 0.0689 | 24.3581 | 3.6001 | 0.4138 | 0.1913 | 0.7224 |
| word_tf_idf | euclidean_l2_svd | 12 | 0.0776 | 20.2223 | 3.3373 | 0.4718 | 0.2288 | 0.7559 |
| char_tf_idf | cosine | 3 | 0.0162 | 18.9788 | 5.4783 | 0.5427 | 0.5822 | 0.7100 |
| char_tf_idf | cosine | 5 | 0.0201 | 14.3102 | 5.8861 | 0.5628 | 0.4217 | 0.7757 |
| char_tf_idf | cosine | 8 | 0.0247 | 10.2965 | 6.0334 | 0.4681 | 0.2110 | 0.7522 |
| char_tf_idf | cosine | 12 | 0.0165 | 7.9819 | 5.6456 | 0.4449 | 0.1392 | 0.7385 |
| char_tf_idf | euclidean_l2_svd | 3 | 0.0543 | 46.2789 | 3.4153 | 0.5477 | 0.5865 | 0.7100 |
| char_tf_idf | euclidean_l2_svd | 5 | 0.0660 | 36.0113 | 3.6674 | 0.5788 | 0.4604 | 0.7819 |
| char_tf_idf | euclidean_l2_svd | 8 | 0.0612 | 27.2746 | 3.0807 | 0.5636 | 0.4478 | 0.7968 |
| char_tf_idf | euclidean_l2_svd | 12 | 0.0750 | 22.3504 | 3.2993 | 0.4956 | 0.2133 | 0.7807 |
| char_binary_3_5 | jaccard | 3 | 0.0004 | n/a | n/a | 0.0016 | -0.0034 | 0.5799 |
| char_binary_3_5 | jaccard | 5 | 0.0003 | n/a | n/a | 0.0031 | -0.0068 | 0.5799 |
| char_binary_3_5 | jaccard | 8 | 0.0003 | n/a | n/a | 0.0139 | -0.0004 | 0.5836 |
| char_binary_3_5 | jaccard | 12 | 0.0003 | n/a | n/a | 0.0221 | 0.0005 | 0.5861 |
## excluding_usgs_automated_alert

- Rows: **755**

| Representation | Metric | k | silhouette | CH | DB | NMI source | ARI source | purity source |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| word_tf_idf | cosine | 3 | 0.0118 | 8.5638 | 7.7175 | 0.3412 | 0.2789 | 0.6662 |
| word_tf_idf | cosine | 5 | 0.0142 | 7.7429 | 7.1326 | 0.3813 | 0.1653 | 0.7219 |
| word_tf_idf | cosine | 8 | 0.0153 | 6.1293 | 6.5992 | 0.3505 | 0.1319 | 0.7046 |
| word_tf_idf | cosine | 12 | 0.0171 | 5.1297 | 5.7615 | 0.4175 | 0.1239 | 0.7576 |
| word_tf_idf | euclidean_l2_svd | 3 | 0.0257 | 20.2425 | 4.9216 | 0.3428 | 0.3158 | 0.6662 |
| word_tf_idf | euclidean_l2_svd | 5 | 0.0343 | 18.5355 | 4.5633 | 0.3960 | 0.2000 | 0.7351 |
| word_tf_idf | euclidean_l2_svd | 8 | 0.0342 | 15.4514 | 3.9504 | 0.3886 | 0.1851 | 0.7391 |
| word_tf_idf | euclidean_l2_svd | 12 | 0.0513 | 13.3695 | 3.5150 | 0.4625 | 0.1753 | 0.7788 |
| char_tf_idf | cosine | 3 | 0.0138 | 10.5882 | 7.0379 | 0.3973 | 0.2758 | 0.6901 |
| char_tf_idf | cosine | 5 | 0.0153 | 8.5643 | 7.0173 | 0.4305 | 0.2574 | 0.7377 |
| char_tf_idf | cosine | 8 | 0.0145 | 6.9805 | 6.2324 | 0.4942 | 0.2208 | 0.7947 |
| char_tf_idf | cosine | 12 | 0.0163 | 5.5335 | 5.7292 | 0.4027 | 0.1139 | 0.7669 |
| char_tf_idf | euclidean_l2_svd | 3 | 0.0303 | 25.2821 | 4.5714 | 0.3250 | 0.1730 | 0.6358 |
| char_tf_idf | euclidean_l2_svd | 5 | 0.0390 | 21.8804 | 3.8197 | 0.4792 | 0.3452 | 0.7616 |
| char_tf_idf | euclidean_l2_svd | 8 | 0.0380 | 17.4192 | 3.8896 | 0.4292 | 0.1880 | 0.7470 |
| char_tf_idf | euclidean_l2_svd | 12 | 0.0514 | 14.9581 | 3.5351 | 0.3945 | 0.1232 | 0.7510 |
| char_binary_3_5 | jaccard | 3 | 0.0004 | n/a | n/a | 0.0016 | -0.0038 | 0.6199 |
| char_binary_3_5 | jaccard | 5 | 0.0004 | n/a | n/a | 0.0031 | -0.0077 | 0.6199 |
| char_binary_3_5 | jaccard | 8 | 0.0003 | n/a | n/a | 0.0172 | 0.0013 | 0.6238 |
| char_binary_3_5 | jaccard | 12 | 0.0003 | n/a | n/a | 0.0329 | 0.0044 | 0.6265 |
## excluding_chile_archive

- Rows: **339**

| Representation | Metric | k | silhouette | CH | DB | NMI source | ARI source | purity source |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| word_tf_idf | cosine | 3 | 0.0576 | 17.2285 | 4.0517 | 0.4028 | 0.2106 | 0.4897 |
| word_tf_idf | cosine | 5 | 0.0448 | 11.6663 | 4.3684 | 0.4059 | 0.1666 | 0.4513 |
| word_tf_idf | cosine | 8 | 0.0510 | 8.9238 | 4.1800 | 0.5517 | 0.3284 | 0.6018 |
| word_tf_idf | cosine | 12 | 0.0613 | 7.1024 | 3.8569 | 0.6140 | 0.3833 | 0.7139 |
| word_tf_idf | euclidean_l2_svd | 3 | 0.0956 | 25.6357 | 3.2696 | 0.4237 | 0.2203 | 0.5015 |
| word_tf_idf | euclidean_l2_svd | 5 | 0.0909 | 18.0861 | 3.6035 | 0.4335 | 0.2823 | 0.5044 |
| word_tf_idf | euclidean_l2_svd | 8 | 0.1001 | 13.7585 | 3.3916 | 0.6651 | 0.5016 | 0.6873 |
| word_tf_idf | euclidean_l2_svd | 12 | 0.1169 | 11.3173 | 3.0206 | 0.5839 | 0.3338 | 0.6549 |
| char_tf_idf | cosine | 3 | 0.0570 | 19.0641 | 4.0121 | 0.4247 | 0.2297 | 0.4956 |
| char_tf_idf | cosine | 5 | 0.0341 | 12.1747 | 4.3874 | 0.4461 | 0.1992 | 0.4838 |
| char_tf_idf | cosine | 8 | 0.0438 | 8.9013 | 4.2474 | 0.5870 | 0.4514 | 0.6578 |
| char_tf_idf | cosine | 12 | 0.0499 | 7.0022 | 4.0761 | 0.6025 | 0.4096 | 0.6873 |
| char_tf_idf | euclidean_l2_svd | 3 | 0.1084 | 30.7248 | 3.0801 | 0.4285 | 0.2229 | 0.5015 |
| char_tf_idf | euclidean_l2_svd | 5 | 0.0913 | 20.0421 | 2.8151 | 0.4176 | 0.1505 | 0.4956 |
| char_tf_idf | euclidean_l2_svd | 8 | 0.0996 | 15.1396 | 3.1448 | 0.5882 | 0.4537 | 0.6313 |
| char_tf_idf | euclidean_l2_svd | 12 | 0.1119 | 12.3950 | 3.1039 | 0.6336 | 0.3880 | 0.6844 |
| char_binary_3_5 | jaccard | 3 | 0.0004 | n/a | n/a | 0.0080 | -0.0017 | 0.2006 |
| char_binary_3_5 | jaccard | 5 | 0.0004 | n/a | n/a | 0.0210 | -0.0011 | 0.2065 |
| char_binary_3_5 | jaccard | 8 | 0.0004 | n/a | n/a | 0.0434 | 0.0009 | 0.2124 |
| char_binary_3_5 | jaccard | 12 | 0.0004 | n/a | n/a | 0.0576 | -0.0020 | 0.2242 |
