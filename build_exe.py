import os
import sys
import subprocess
import shutil
from pathlib import Path

def build_executable():
    """构建可执行文件"""
    
    # 获取当前脚本所在目录
    current_dir = Path(__file__).parent
    main_py_path = current_dir / "main.py"
    
    print(f"当前目录: {current_dir}")
    print(f"main.py路径: {main_py_path}")
    
    # 检查main.py是否存在
    if not main_py_path.exists():
        print("错误: 找不到main.py文件")
        print("请确保main.py与build_exe.py在同一目录下")
        return False
    
    # 检查PyInstaller是否安装
    try:
        import PyInstaller
        print("PyInstaller已安装")
    except ImportError:
        print("正在安装PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # 创建构建目录
    build_dir = current_dir / "build"
    dist_dir = current_dir / "dist"
    
    if build_dir.exists():
        shutil.rmtree(build_dir)
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    
    # 切换到当前目录
    os.chdir(current_dir)
    
    # PyInstaller配置 - 简化版本
    pyinstaller_cmd = [
        "pyinstaller",
        "--name=图片相似度检测工具",
        "--onefile",
        "--windowed",
        "--add-data=requirements.txt;.",
        "--hidden-import=skimage.metrics",
        "--hidden-import=skimage.filters",
        "--hidden-import=PIL._imaging",
        "--hidden-import=PIL.Image",
        "--hidden-import=cv2",
        "--hidden-import=chardet",
        "--clean",
        "main.py"
    ]
    
    print("开始构建可执行文件...")
    print(f"执行命令: {' '.join(pyinstaller_cmd)}")
    
    try:
        result = subprocess.run(pyinstaller_cmd, capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            print("构建成功！")
            
            # 复制必要的文件到dist目录
            exe_path = dist_dir / "图片相似度检测工具.exe"
            if exe_path.exists():
                print(f"可执行文件位置: {exe_path}")
                
                # 创建示例文件
                create_sample_files(dist_dir)
                
                print("\n🎉 打包完成！")
                print(f"可执行文件: {exe_path}")
                print("您可以将整个dist文件夹分发给其他用户使用")
            else:
                print("警告: 可执行文件未找到")
        else:
            print(f"构建失败，返回码: {result.returncode}")
            print(f"标准输出: {result.stdout}")
            print(f"错误输出: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"构建过程中出现异常: {e}")
        return False
    
    return True

def create_sample_files(dist_dir):
    """创建示例文件"""
    # 创建示例CSV文件
    sample_csv = dist_dir / "示例数据.csv"
    sample_content = """1,棉致新款重磅圆领卫衣情侣棉休闲百搭潮流春秋冬季印花套头上衣,38.89,https://img.pddpic.com/gaudit-image/2025-08-26/05bc16c805dce72663bc221a5329c57d.jpeg
2,FALIAMS港风复古纯棉短袖t恤男女款夏季潮流宽松小众简约情侣上,9.8,https://img.pddpic.com/gaudit-image/2025-05-12/34646db6cf0a876ffdb1bdae6d9c59be.jpeg
3,回力黑色宇航员男士纯棉长袖T恤春秋薄款宽松大码青少年打底衫潮,39.2,https://img.pddpic.com/gaudit-image/2023-08-11/bda568279e13fa8431c6a7d93bde001a.jpeg"""
    
    try:
        with open(sample_csv, 'w', encoding='utf-8') as f:
            f.write(sample_content)
        print(f"示例数据文件已创建: {sample_csv}")
    except Exception as e:
        print(f"创建示例文件失败: {e}")
    
    # 创建使用说明
    readme = dist_dir / "使用说明.txt"
    readme_content = """图片相似度检测工具 使用说明

📁 文件结构：
图片相似度检测工具.exe  # 主程序
示例数据.csv           # 示例数据文件
使用说明.txt           # 本文件

📋 数据文件要求：
- 支持Excel(.xlsx/.xls)和CSV格式
- 文件应包含以下列：
  第1列: ID或序号
  第2列: 商品名称
  第3列: 价格
  第4列: 图片URL地址

🎯 使用方法：
1. 准备数据文件（参考示例数据.csv）
2. 准备一个包含现有图片的文件夹
3. 双击运行"图片相似度检测工具.exe"
4. 在界面中选择数据文件
5. 选择比较文件夹
6. 点击"开始处理"按钮
7. 等待处理完成

📊 输出结果：
- processed_原文件名：处理结果文件
- downloaded_images_日期：下载的图片文件夹
- 结果文件包含相似度检测结果

⚠️ 注意事项：
- 确保计算机可以访问互联网（用于下载图片）
- 支持的图片格式：jpg, png, jpeg, bmp, gif, webp
- 处理过程中可以点击"停止处理"中断操作
- 建议先使用示例文件测试

🆘 常见问题：
1. 如果程序无法启动，请安装Microsoft Visual C++ Redistributable
2. 如果图片下载失败，请检查网络连接和URL有效性
3. 如果出现乱码，请确保数据文件使用正确的编码

技术支持：如有问题请联系开发人员
"""
    
    try:
        with open(readme, 'w', encoding='utf-8') as f:
            f.write(readme_content)
        print(f"使用说明已创建: {readme}")
    except Exception as e:
        print(f"创建使用说明失败: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("图片相似度检测工具 - 打包程序")
    print("=" * 50)
    
    success = build_executable()
    
    if success:
        print("\n✅ 打包成功完成！")
        input("按Enter键退出...")
    else:
        print("\n❌ 打包失败！")
        input("按Enter键退出...")