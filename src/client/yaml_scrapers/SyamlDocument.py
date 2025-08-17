import yaml

class SyamlLoader(yaml.SafeLoader):
    pass

def custom_key_value_constructor(loader, node):
    mapping = loader.construct_mapping(node, deep=True)
    new_mapping = {}
    for key, value in mapping.items():
        if isinstance(key, str) and key.startswith("§"):
            new_mapping[key[1:]] = value
        else:
            new_mapping[key] = value
    return new_mapping

SyamlLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    custom_key_value_constructor
)

class SYAMLDocument:
    def __init__(self, scraper_path: str):
        with open(scraper_path, "r", encoding="utf-8") as f:
            yaml_text = f.read()
            self.data = yaml.load(yaml_text, Loader=SyamlLoader)

    def formated(self, **fmt_kwargs):
        return self._format_strings(self.data, **fmt_kwargs)

    def _format_strings(self, obj, **fmt_kwargs):
        if isinstance(obj, dict):
            # process values only, not keys
            return {k: self._format_strings(v, **fmt_kwargs) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._format_strings(v, **fmt_kwargs) for v in obj]
        elif isinstance(obj, str):
            try:
                return obj.format(**fmt_kwargs)
            except (KeyError, IndexError):
                # Optional: keep unformatted strings if missing data
                return obj
        else:
            return obj