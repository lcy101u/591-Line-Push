from dataclasses import dataclass


@dataclass(frozen=True)
class Listing:
    id: str          # 取自 591 連結的數字 ID,唯一鍵
    title: str
    price: int       # 月租金,整數(元)
    district: str    # 行政區,如「大安區」
    link: str        # 完整網址
