import sys

import yaml

failed = False
for name in sys.argv[1:]:
    with open(name, "rb") as file:
        try:
            for _ in yaml.parse(file, Loader=yaml.CSafeLoader):
                pass
        except yaml.YAMLError as error:
            print(name, error)
            failed = True
sys.exit(failed)
