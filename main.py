import os
import pandas as pd
import requests
from PIL import Image
import cv2
import numpy as np
from datetime import datetime
import hashlib
from skimage.metrics import structural_similarity as ssim
import warnings
import chardet
warnings.filterwarnings('ignore')

class ImageProcessor:
    def __init__(self):
        self.downloaded_images = {}
        self.existing_images = {}
    
    def detect_encoding(self, file_path):
        """检测文件编码"""
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read()
                result = chardet.detect(raw_data)
                encoding = result['encoding']
                confidence = result['confidence']
                print(f"检测到文件编码: {encoding}, 置信度: {confidence:.2f}")
                return encoding if confidence > 0.7 else 'utf-8'
        except Exception as e:
            print(f"编码检测失败: {e}, 使用默认编码utf-8")
            return 'utf-8'
        
    def read_file(self, file_path):
        """读取Excel或CSV文件，自动处理编码问题"""
        if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
            df = pd.read_excel(file_path)
        else:
            # 尝试多种编码方式
            encodings = ['utf-8', 'gbk', 'gb2312', 'latin1', 'iso-8859-1']
            df = None
            
            # 首先检测编码
            detected_encoding = self.detect_encoding(file_path)
            if detected_encoding:
                encodings.insert(0, detected_encoding)
            
            for encoding in encodings:
                try:
                    print(f"尝试使用编码: {encoding}")
                    df = pd.read_csv(file_path, encoding=encoding, header=None)  # 没有表头
                    print(f"成功使用编码: {encoding}")
                    break
                except UnicodeDecodeError:
                    print(f"编码 {encoding} 失败，尝试下一种...")
                    continue
                except Exception as e:
                    print(f"使用编码 {encoding} 时出错: {e}")
                    continue
            
            if df is None:
                # 如果所有编码都失败，尝试使用错误处理
                try:
                    print("尝试使用错误处理方式读取...")
                    df = pd.read_csv(file_path, encoding='utf-8', errors='ignore', header=None)
                except Exception as e:
                    raise Exception(f"无法读取文件，所有编码方式都失败: {e}")
        
        return df
    
    def download_image(self, url, save_path):
        """下载图片到本地"""
        try:
            # 添加headers模拟浏览器访问
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, timeout=30, headers=headers)
            response.raise_for_status()
            
            # 检查是否为图片
            content_type = response.headers.get('content-type', '')
            if not content_type.startswith('image/'):
                print(f"警告: URL返回的内容不是图片: {content_type}")
            
            # 获取文件大小
            file_size = len(response.content)
            
            with open(save_path, 'wb') as f:
                f.write(response.content)
            print(f"✅ 图片下载成功: {save_path} ({file_size} bytes)")
            return True
        except Exception as e:
            print(f"❌ 下载图片失败: {url}, 错误: {e}")
            return False
    
    def load_image(self, image_path):
        """加载图片并转换为灰度图"""
        try:
            if image_path.startswith('http'):
                # 如果是网络图片，先下载临时文件
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.get(image_path, timeout=10, headers=headers)
                img_array = np.frombuffer(response.content, np.uint8)
                image = cv2.imdecode(img_array, cv2.IMREAD_GRAYSCALE)
            else:
                image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            
            if image is None:
                print(f"无法加载图片: {image_path}")
                return None
                
            # 调整图片大小为标准尺寸以提高比较效率
            image = cv2.resize(image, (256, 256))
            return image
        except Exception as e:
            print(f"加载图片失败: {image_path}, 错误: {e}")
            return None
    
    def calculate_similarity(self, img1, img2):
        """计算两张图片的结构相似性(SSIM)"""
        try:
            # 确保图片尺寸相同
            if img1.shape != img2.shape:
                img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))
            
            # 使用结构相似性指数
            similarity, _ = ssim(img1, img2, full=True)
            return similarity
        except Exception as e:
            print(f"计算相似度失败: {e}")
            return 0
    
    def scan_existing_images(self, folders):
        """扫描指定文件夹中的所有图片"""
        existing_images = {}
        
        for folder in folders:
            if not os.path.exists(folder):
                print(f"文件夹不存在: {folder}")
                continue
                
            print(f"扫描文件夹: {folder}")
            image_count = 0
            for root, dirs, files in os.walk(folder):
                for file in files:
                    if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')):
                        file_path = os.path.join(root, file)
                        try:
                            img = self.load_image(file_path)
                            if img is not None:
                                existing_images[file_path] = img
                                image_count += 1
                        except Exception as e:
                            print(f"扫描图片失败: {file_path}, 错误: {e}")
            
            print(f"在文件夹 {folder} 中找到 {image_count} 张图片")
        
        return existing_images
    
    def process_images(self, input_file, compare_folders=None):
        """主处理函数"""
        if compare_folders is None:
            compare_folders = ['.']  # 默认当前文件夹
        
        # 读取文件
        print("正在读取文件...")
        df = self.read_file(input_file)
        print(f"成功读取文件，共 {len(df)} 行数据")
        
        # 显示列结构
        print(f"文件列结构: 共 {len(df.columns)} 列")
        for i, col in enumerate(df.columns):
            sample_values = df.iloc[:3, i].tolist() if len(df) >= 3 else df.iloc[:, i].tolist()
            print(f"  第{i}列: 前几个值示例: {sample_values}")
        
        # 图片URL在第三列（索引3）
        image_col_index = 3
        
        # 创建新的数据框，确保列对齐
        # 原始数据列
        result_data = []
        for index, row in df.iterrows():
            result_data.append({
                'ID': row[0] if len(row) > 0 else '',
                '商品名': row[1] if len(row) > 1 else '',
                '价格': row[2] if len(row) > 2 else '',
                '图片URL': row[3] if len(row) > 3 else '',
                '是否相似': '',
                '相似文件': ''
            })
        
        result_df = pd.DataFrame(result_data)
        
        # 扫描现有图片
        print("正在扫描现有图片...")
        self.existing_images = self.scan_existing_images(compare_folders)
        print(f"扫描到 {len(self.existing_images)} 张现有图片")
        
        # 获取当天日期和文件名
        today = datetime.now().strftime("%Y%m%d")
        base_filename = os.path.splitext(os.path.basename(input_file))[0]
        
        # 创建下载目录
        download_dir = f"downloaded_images_{today}"
        if not os.path.exists(download_dir):
            os.makedirs(download_dir)
            print(f"创建下载目录: {download_dir}")
        
        # 处理每一行
        print("开始处理图片...")
        success_count = 0
        fail_count = 0
        
        for index, row in result_df.iterrows():
            image_url = str(row['图片URL']).strip()
            
            if not image_url or image_url == 'nan' or not image_url.startswith(('http://', 'https://')):
                print(f"跳过第 {index+1} 行: 图片地址无效")
                result_df.at[index, '是否相似'] = "Invalid URL"
                fail_count += 1
                continue
                
            print(f"处理第 {index+1} 行: {image_url}")
            
            # 生成新文件名
            new_filename = f"{today}_{base_filename}_{index+1}.jpg"
            save_path = os.path.join(download_dir, new_filename)
            
            # 下载图片
            if self.download_image(image_url, save_path):
                downloaded_img = self.load_image(save_path)
                if downloaded_img is None:
                    print(f"图片加载失败: {save_path}")
                    result_df.at[index, '是否相似'] = "Load Failed"
                    fail_count += 1
                    continue
                    
                self.downloaded_images[save_path] = downloaded_img
                
                # 比较相似度
                similar_found = False
                similar_files = []
                
                # 与现有图片比较
                for existing_path, existing_img in self.existing_images.items():
                    similarity = self.calculate_similarity(downloaded_img, existing_img)
                    if similarity >= 0.85:
                        similar_found = True
                        similar_files.append(f"{os.path.basename(existing_path)}({similarity:.2f})")
                        print(f"找到相似图片: {similar_files[-1]}")
                        break
                
                # 与已下载的其他图片比较
                if not similar_found:
                    for downloaded_path, other_img in self.downloaded_images.items():
                        if downloaded_path != save_path:
                            similarity = self.calculate_similarity(downloaded_img, other_img)
                            if similarity >= 0.85:
                                similar_found = True
                                similar_files.append(f"{os.path.basename(downloaded_path)}({similarity:.2f})")
                                print(f"找到相似图片: {similar_files[-1]}")
                                break
                
                # 更新结果数据框
                result_df.at[index, '是否相似'] = "Yes" if similar_found else "No"
                result_df.at[index, '相似文件'] = "; ".join(similar_files) if similar_found else ""
                success_count += 1
                
                if similar_found:
                    print(f"第 {index+1} 行: 找到相似图片")
                else:
                    print(f"第 {index+1} 行: 未找到相似图片")
            
            else:
                result_df.at[index, '是否相似'] = "Download Failed"
                fail_count += 1
        
        # 保存结果 - 修复编码和列对齐问题
        output_file = f"processed_{os.path.basename(input_file)}"
        try:
            if input_file.endswith('.xlsx') or input_file.endswith('.xls'):
                result_df.to_excel(output_file, index=False)
                print(f"处理完成！Excel结果保存在: {output_file}")
            else:
                # 对于CSV，使用GBK编码确保Excel正确显示中文
                result_df.to_csv(output_file, index=False, encoding='gbk')
                print(f"处理完成！CSV结果保存在: {output_file} (使用GBK编码)")
            
            print(f"图片下载到: {download_dir}")
            print(f"成功处理: {success_count} 张图片")
            print(f"处理失败: {fail_count} 张图片")
            
            # 显示结果预览
            print("\n结果预览:")
            print(result_df.head())
            
        except Exception as e:
            print(f"保存结果文件失败: {e}")
            # 尝试其他编码保存
            try:
                result_df.to_csv(output_file, index=False, encoding='utf-8-sig')
                print(f"使用UTF-8-BOM编码保存成功: {output_file}")
            except Exception as e2:
                print(f"所有保存方式都失败: {e2}")
        
        return result_df

def main():
    # 使用示例
    processor = ImageProcessor()
    
    # 输入文件路径
    input_file = r"D:\code\CrossBorderECommerce\20251124\Book1.csv"
    
    # 比较文件夹路径
    compare_folders_input = r"D:\code\CrossBorderECommerce\20251124"
    
    # 处理比较文件夹
    if compare_folders_input:
        # 如果路径中包含逗号，则分割成多个文件夹
        if ',' in compare_folders_input:
            compare_folders = [folder.strip() for folder in compare_folders_input.split(',')]
        else:
            compare_folders = [compare_folders_input.strip()]
    else:
        compare_folders = ['.']
    
    print(f"输入文件: {input_file}")
    print(f"比较文件夹: {compare_folders}")
    
    if not os.path.exists(input_file):
        print("输入文件不存在！")
        return
    
    # 检查比较文件夹是否存在
    for folder in compare_folders:
        if not os.path.exists(folder):
            print(f"警告: 比较文件夹不存在: {folder}")
    
    try:
        result_df = processor.process_images(input_file, compare_folders)
        print("\n处理完成！")
        print(f"总共处理了 {len(result_df)} 行数据")
        
        # 显示统计信息
        yes_count = (result_df['是否相似'] == "Yes").sum()
        no_count = (result_df['是否相似'] == "No").sum()
        fail_count = ((result_df['是否相似'] == "Download Failed") | 
                     (result_df['是否相似'] == "Load Failed") | 
                     (result_df['是否相似'] == "Invalid URL")).sum()
        
        print(f"找到相似图片的行数: {yes_count}")
        print(f"未找到相似图片的行数: {no_count}")
        print(f"处理失败的行数: {fail_count}")
        
    except Exception as e:
        print(f"处理过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()