"""English-speaking-world comparison from outputs/country_features/name_country_features.parquet (run from kit root)."""
import pandas as pd, numpy as np
d = pd.read_parquet('outputs/country_features/name_country_features.parquet')
core = ['US', 'GB', 'CA', 'AU', 'NZ', 'IE']; wide = ['ZA', 'IN', 'SG', 'NG', 'PH', 'HK', 'KE', 'PK', 'MY', 'JM']
d = d[d.country.isin(core + wide)]
F = ['key_len', 'n_tokens', 'is_dict', 'is_compound', 'coined', 'vowel_ratio', 'ends_vowel', 'double_letter', 'max_cons_run', 'has_digit', 'n_sources']
g = d.groupby('country'); p = g[F].mean().round(3); p.insert(0, 'n', g.size()); p.insert(1, 'n_tierA', g.tier.apply(lambda s: (s == 'A').sum())); p['group'] = ['core' if c in core else 'other' for c in p.index]
s = d[d.n_tokens == 1]; gs = s.groupby('country'); p['sw_n'] = gs.size(); p['sw_dict'] = gs.is_dict.mean().round(3); p['sw_compound'] = gs.is_compound.mean().round(3); p['sw_coined'] = gs.coined.mean().round(3); p['sw_len'] = gs.key_len.mean().round(2)
dd = d[d.is_dict & d.deep_family.notna()]; mix = dd.groupby(['country', 'deep_family']).size().unstack(fill_value=0); mix = mix.div(mix.sum(1), axis=0).round(3); mix = mix[mix.sum().sort_values(ascending=False).head(8).index]
p = p.join(mix.add_prefix('fam_')); p.sort_values('n', ascending=False).to_csv('outputs/country_features/english_world_profile.csv')
X = p[['sw_len', 'sw_dict', 'sw_compound', 'sw_coined']]; Z = (X - X.mean()) / X.std()
D = pd.DataFrame(np.linalg.norm(Z.values[:, None] - Z.values[None], axis=2), index=Z.index, columns=Z.index).round(2); D.to_csv('outputs/country_features/english_world_distance.csv')
print(p[['n', 'n_tierA', 'sw_n', 'sw_len', 'sw_dict', 'sw_compound', 'sw_coined']].sort_values('n', ascending=False).to_string()); print(D.loc['IN'].sort_values().head(6))
