"""Material palette tuned for a maintained, grey-brick courtyard under diffuse daylight.
Prepared maps are local inputs for the full model only.
"""

from meshlib import *


def palette(s):
    def p(k, c, tex=None, r=0.8, m=0, n=None, strength=0.4, **extra):
        s.mat(
            k,
            c,
            TEX / (tex + ".jpg") if tex else None,
            rough=r,
            metal=m,
            normal=TEX / (n + "_nor_gl.jpg") if n else None,
            normal_scale=strength,
            **extra,
        )

    p("旧青砖", "cbd0d5", "grey-brick", 0.86, 0, "grey-brick", 0.92)
    p("黛砖", "858e9e", "grey-brick", 0.78, 0, "grey-brick", 0.73)
    p("砖饰带", "828281", "stone", 0.84, 0, "grey_plaster_02", 0.42)
    p("墙腰麻石", "babab1", "stone", 0.78, 0, "grey_plaster_02", 0.52)
    p("粉墙", "f1ebdd", "plaster", 0.94, 0, "white_plaster_02", 0.4)
    p("灰浆", "d1cfc2", "plaster", 0.95, 0, "white_plaster_02")
    p("石雕", "e7e2d7", "plaster", 0.79, 0, "white_plaster_02", 0.2)
    p("石雕阴刻", "c5bba9", "plaster", 0.84)
    p("红麻石", "a75c50", "granite", 0.41)
    p("湿石", "bbb9b6", "stone-paving", 0.357, 0, "grey_plaster_02", 0.125)
    p("雨石", "afafad", "stone-paving", 0.282, 0, "grey_plaster_02", 0.07)
    p("细麻石", "d4cfc3", "stone", 0.56, 0, "grey_plaster_02", 0.21)
    p("青条石", "777878", "stone", 0.42)
    p("槽石", "555858", "stone", 0.36)
    p("石板间缝", "3d403e", "paving", 0.81)
    p("鹅卵石", "e7ebe3", "stone_tiles", 0.78)
    p("泥土", "413c32", "stone", 0.92)
    p("青苔", "767643", "stone", 0.89)
    p("脊瓦", "9a9b9b", "stone", 0.74, 0, "grey_plaster_02", 0.32)
    p("筒瓦", "a6a9ac", "tile", 0.61)
    p("瓦当", "a1a3a3", "stone", 0.58)
    p("瓦底", "4f5152", "stone", 0.8)
    p("老杉木", "754f39", "elm", 0.62, 0, "elm", 0.17)
    p("浅杉", "a9856b", "elm", 0.55, 0, "elm", 0.21)
    p("栗色木窗", "996852", "fresh-lacquer", 0.44, 0, "elm", 0.28)
    p("褪色窗棂", "ab806a", "elm", 0.52, 0, "elm", 0.18)
    p("黑漆木", "452f29", "elm", 0.61, 0, "elm", 0.22)
    p("桐油木", "7b4830", "fresh-lacquer", 0.49, 0, "elm", 0.2)
    p("朱漆", "7d342b", "fresh-lacquer", 0.41)
    p("暗门窗", "503833", "fresh-lacquer", 0.52)
    p("匾木", "c77b42", "fresh-lacquer", 0.43)
    p("钛金", "e3b367", None, 0.32, 0.65)
    p("鎏金", "f6c465", None, 0.37, 0.42, emit=0.08)
    p("黄铜", "b68d54", None, 0.28, 0.86)
    p("老铁", "434340", None, 0.56, 0.51)
    p("玄铁", "313534", None, 0.5, 0.38)
    p("银灰", "8b8f8f", None, 0.4, 0.69)
    p("象牙", "eee9d8", None, 0.58)
    p("黑", "222021", None, 0.78)
    p("深窗", "26302e", None, 0.21, 0.39)
    p("青窗", "425456", None, 0.19, 0.47)
    p("茶窗", "544b40", None, 0.24, 0.25)
    p("暖窗", "927355", None, 0.36, 0.32, emit=0.20)
    p("展柜玻璃", "b8cec9", None, 0.10, 0.33, opacity=0.17, double=False)
    p("玻璃边", "87a7a1", None, 0.18, 0.34, opacity=0.52)
    p("红绸", "b12621", "plaster", 0.65, emit=0.07)
    p("漆红", "ad2529", None, 0.46, 0.16)
    p("窗花红", "bb392d", None, 0.46, 0.15)
    p("纸灯", "ffe7b8", None, 0.6, emit=0.48)
    p("暖灯", "ffedcf", None, 0.43, emit=3.8)
    p("展陈灯", "ffebd8", None, 0.4, emit=2.1)
    p("矿棉板", "f5efe4", "plaster", 0.92)
    p("白橡", "cfad85", "elm", 0.67)
    p("展陈铜", "a45131", "plaster", 0.66)
    p("铜褐", "683526", "elm", 0.64)
    p("博物馆红", "962818", "plaster", 0.62)
    p("米黄地坪", "e0cfb1", "plaster", 0.39)
    p("麻布", "f5ead3", "plaster", 0.95)
    p("纸白", "ede4c9", "plaster", 0.97)
    p("棉布", "eae0c9", "plaster", 0.96)
    p("窑蓝", "34455b", None, 0.67)
    p("木皮", "c7d6e4", "chinese_hackberry_bark_Diffuse", 0.95, 0, "chinese_hackberry_bark", 0.67)
    p("白树干", "cdcec2", "plaster", 0.82)
    p("树竹", "798453", "elm", 0.81)
    p("青叶", "86a262", None, 0.72, emit=0.15)
    p("细叶", "849e68", None, 0.72, emit=0.215)
    p("枯叶", "b79e46", None, 0.93)
