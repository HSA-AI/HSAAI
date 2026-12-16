from types import MappingProxyType
COMPONENTS = ('HR','IT','FIN','PROC','LEGAL','OPS','KNOW','EXEC','Dialogue','Intent','KNOW-Pulse')
AGENTS = MappingProxyType(dict(hr='HR',it='IT',fin='FIN',proc='PROC',legal='LEGAL',ops='OPS',know='KNOW',exec='EXEC'))
CATALOG_KEYS = MappingProxyType(dict(hr='hr',it='it',fin='finance',proc='procurement',legal='legal',ops='operations',know='knowledge',exec='executive'))
BUNDLE_SHA256 = '248b949e4ffaac5fea9f48082125f19b22d1c1383ba0e07fc07637b4bb4979f3'
