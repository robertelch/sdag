import yaml 

file_path = "./src/client/yaml/test.syaml"

with open(file_path, "r", encoding="utf-8") as f:
    lines = f.readlines()
    raw_lines = [line for line in lines if not line.startswith("§")]
    preprocessed_lines = [(line.strip().split(" ", 1)[0].replace("§","").replace(":",""),line.strip().split(" ", 1)[1]) for line in lines if not line in raw_lines]

yaml_text = "".join(raw_lines)

data = yaml.safe_load(yaml_text)
for l in preprocessed_lines:
    data[l[0]] = l[1]
print(data)
