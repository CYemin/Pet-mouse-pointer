"""兼容 Pillow 10 至 12 的像素读取接口。"""


def pixels_of(image):
    if hasattr(image, "get_flattened_data"):
        return image.get_flattened_data()
    return image.getdata()
