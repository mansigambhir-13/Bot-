-- Sample data for testing the get_cloths tool with Supabase
-- Run this in your Supabase SQL editor if you need test data

-- Insert sample clothing products
INSERT INTO public.products (sku_number, product_name, category, size, color, price, stock_qty, product_image)
VALUES 
  (1001, 'Classic Cotton T-Shirt', 'tshirt', 'M', 'Blue', 299.99, 50, 'https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400'),
  (1002, 'Formal White Shirt', 'shirt', 'L', 'White', 899.99, 30, 'https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=400'),
  (1003, 'Denim Jeans', 'jeans', '32', 'Blue', 1299.99, 25, 'https://images.unsplash.com/photo-1542272604-787c3835535d?w=400'),
  (1004, 'Summer Dress', 'dress', 'S', 'Yellow', 799.99, 40, 'https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=400'),
  (1005, 'Casual T-Shirt', 'tshirt', 'L', 'Red', 399.99, 60, 'https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=400'),
  (1006, 'Business Shirt', 'shirt', 'M', 'Light Blue', 1199.99, 20, 'https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=400'),
  (1007, 'Sports T-Shirt', 'tshirt', 'XL', 'Black', 599.99, 35, 'https://images.unsplash.com/photo-1503341504253-dff4815485f1?w=400'),
  (1008, 'Evening Dress', 'dress', 'M', 'Black', 1599.99, 15, 'https://images.unsplash.com/photo-1566479179817-c0eeab4c2db1?w=400'),
  (1009, 'Polo Shirt', 'shirt', 'L', 'Navy', 699.99, 45, 'https://images.unsplash.com/photo-1586790170083-2f9ceadc732d?w=400'),
  (1010, 'Graphic T-Shirt', 'tshirt', 'M', 'White', 459.99, 55, 'https://images.unsplash.com/photo-1581655353564-df123a1eb820?w=400'),
  (1011, 'Floral Dress', 'dress', 'L', 'Pink', 999.99, 30, 'https://images.unsplash.com/photo-1572804013309-59a88b7e92f1?w=400'),
  (1012, 'Skinny Jeans', 'jeans', '30', 'Black', 1399.99, 20, 'https://images.unsplash.com/photo-1475178626620-a4d074967452?w=400'),
  (1013, 'Hoodie', 'hoodie', 'XL', 'Gray', 899.99, 35, 'https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=400'),
  (1014, 'Blazer', 'blazer', 'L', 'Charcoal', 2499.99, 12, 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400'),
  (1015, 'Maxi Dress', 'dress', 'M', 'Green', 1199.99, 25, 'https://images.unsplash.com/photo-1485462537746-965f33f7f6a7?w=400')
ON CONFLICT (sku_number) DO NOTHING;

-- Verify the data was inserted
SELECT 
  COUNT(*) as total_products,
  COUNT(DISTINCT category) as categories,
  MIN(price) as min_price,
  MAX(price) as max_price,
  SUM(stock_qty) as total_stock
FROM public.products;

-- Show sample data by category
SELECT 
  category,
  COUNT(*) as count,
  ROUND(AVG(price), 2) as avg_price,
  SUM(stock_qty) as total_stock
FROM public.products
GROUP BY category
ORDER BY category;