from pathlib import Path

folder = Path(r"C:\Users\lizus\Desktop\物理世界\data\rds_hq")

if folder.exists():
    files = sorted(folder.rglob("*"))

    print(f"共找到 {sum(f.is_file() for f in files)} 个文件\n")

    for file in files:
        if file.is_file():
            print(file.relative_to(folder))
else:
    print("文件夹不存在！")