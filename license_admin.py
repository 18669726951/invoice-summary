import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from license_guard import LICENSE_FILENAME, sign_payload


def build_license(target_machine, customer="", expires=""):
    payload = {
        "product": "发票整理工具",
        "machine_code": target_machine.strip().upper(),
        "customer": customer.strip(),
        "issued": date.today().isoformat(),
        "expires": expires,
    }
    return {
        "license": payload,
        "signature": sign_payload(payload),
    }


def main():
    parser = argparse.ArgumentParser(description="签发发票整理工具离线授权")
    parser.add_argument("machine_code", help="客户软件界面显示的机器码")
    parser.add_argument("--customer", default="", help="客户名称或备注")
    parser.add_argument("--days", type=int, default=365, help="授权天数；0 表示永久")
    parser.add_argument(
        "-o",
        "--output",
        default=LICENSE_FILENAME,
        help=f"输出文件，默认 {LICENSE_FILENAME}",
    )
    args = parser.parse_args()

    if args.days < 0:
        parser.error("--days 不能为负数")

    expires = ""
    if args.days:
        expires = (date.today() + timedelta(days=args.days)).isoformat()

    document = build_license(
        target_machine=args.machine_code,
        customer=args.customer,
        expires=expires,
    )
    output_path = Path(args.output).resolve()
    output_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"授权已生成：{output_path}")
    print(f"机器码：{document['license']['machine_code']}")
    print(f"客户：{document['license']['customer'] or '未填写'}")
    print(f"到期：{document['license']['expires'] or '永久'}")


if __name__ == "__main__":
    main()
