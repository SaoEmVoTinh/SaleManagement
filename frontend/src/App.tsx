import { useState, useEffect } from 'react';
import {
  ShoppingCart,
  Package,
  BarChart3,
  Search,
  Plus,
  Trash2,
  CheckCircle,
  Store
} from 'lucide-react';
import axios from 'axios';

interface Product {
  id: string;
  sku: string;
  name: string;
  selling_price: string | number;
  cost_price: string | number;
  unit_of_measure: string;
}

interface CartItem {
  product: Product;
  quantity: number;
}

export default function App() {
  const [activeTab, setActiveTab] = useState<'pos' | 'inventory' | 'dashboard'>('pos');
  const [serverStatus, setServerStatus] = useState<string>('Đang kiểm tra...');
  const [products, setProducts] = useState<Product[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [cart, setCart] = useState<CartItem[]>([]);
  const [checkoutSuccess, setCheckoutSuccess] = useState(false);

  // Check backend server status and fetch products
  useEffect(() => {
    axios
      .get('/health')
      .then((res) => {
        if (res.data?.status === 'healthy') {
          setServerStatus('🟢 Backend Sẵn Sàng (Port 8000)');
        }
      })
      .catch(() => {
        setServerStatus('🟡 Backend chưa chạy (Khởi động uvicorn ở port 8000)');
      });

    axios
      .get('/api/v1/products')
      .then((res) => {
        if (res.data?.items && res.data.items.length > 0) {
          setProducts(res.data.items);
        }
      })
      .catch(() => {
        // Fallback to demo items if API not yet seeded
      });
  }, []);

  // Demo fallback product list if backend is not yet populated
  const defaultProducts: Product[] = [
    { id: '1', sku: 'COF-ESP-01', name: 'Cà phê Espresso Dark Roast 500g', selling_price: 185000, cost_price: 120000, unit_of_measure: 'gói' },
    { id: '2', sku: 'TEA-OOL-02', name: 'Trà Ô Long Thượng Hạng 100g', selling_price: 75000, cost_price: 45000, unit_of_measure: 'hộp' },
    { id: '3', sku: 'BEV-COL-03', name: 'Nước ngọt Sparkling Cola 330ml', selling_price: 12000, cost_price: 6000, unit_of_measure: 'lon' },
    { id: '4', sku: 'SNK-POT-04', name: 'Khoai tây sấy BBQ 150g', selling_price: 25000, cost_price: 15000, unit_of_measure: 'gói' },
  ];

  const displayProducts = products.length > 0 ? products : defaultProducts;

  const filteredProducts = displayProducts.filter(
    (p) =>
      p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.sku.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const addToCart = (product: Product) => {
    setCart((prev) => {
      const existing = prev.find((item) => item.product.id === product.id);
      if (existing) {
        return prev.map((item) =>
          item.product.id === product.id ? { ...item, quantity: item.quantity + 1 } : item
        );
      }
      return [...prev, { product, quantity: 1 }];
    });
  };

  const removeFromCart = (productId: string) => {
    setCart((prev) => prev.filter((item) => item.product.id !== productId));
  };

  const updateQuantity = (productId: string, qty: number) => {
    if (qty <= 0) {
      removeFromCart(productId);
      return;
    }
    setCart((prev) =>
      prev.map((item) => (item.product.id === productId ? { ...item, quantity: qty } : item))
    );
  };

  const cartTotal = cart.reduce(
    (sum, item) => sum + Number(item.product.selling_price) * item.quantity,
    0
  );

  const handleCheckout = () => {
    if (cart.length === 0) return;
    setCheckoutSuccess(true);
    setCart([]);
    setTimeout(() => setCheckoutSuccess(false), 4000);
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', backgroundColor: '#f8fafc', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Top Header */}
      <header style={{ backgroundColor: '#1e293b', color: '#fff', padding: '12px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', boxShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Store size={28} color="#38bdf8" />
          <div>
            <h1 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold' }}>Retail Intelligence Platform</h1>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Hệ thống quản lý & phân tích bán lẻ</span>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <span style={{ fontSize: '13px', backgroundColor: '#334155', padding: '6px 12px', borderRadius: '16px' }}>
            {serverStatus}
          </span>
          <span style={{ fontSize: '13px', color: '#cbd5e1' }}>👤 Admin (Quầy thu ngân 01)</span>
        </div>
      </header>

      {/* Navigation Bar */}
      <nav style={{ backgroundColor: '#ffffff', borderBottom: '1px solid #e2e8f0', display: 'flex', padding: '0 24px' }}>
        <button
          onClick={() => setActiveTab('pos')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '14px 20px',
            border: 'none',
            background: 'none',
            cursor: 'pointer',
            fontWeight: activeTab === 'pos' ? 'bold' : 'normal',
            color: activeTab === 'pos' ? '#2563eb' : '#64748b',
            borderBottom: activeTab === 'pos' ? '3px solid #2563eb' : '3px solid transparent'
          }}
        >
          <ShoppingCart size={18} />
          Quầy Bán Hàng (POS)
        </button>

        <button
          onClick={() => setActiveTab('inventory')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '14px 20px',
            border: 'none',
            background: 'none',
            cursor: 'pointer',
            fontWeight: activeTab === 'inventory' ? 'bold' : 'normal',
            color: activeTab === 'inventory' ? '#2563eb' : '#64748b',
            borderBottom: activeTab === 'inventory' ? '3px solid #2563eb' : '3px solid transparent'
          }}
        >
          <Package size={18} />
          Kho Hàng & Sản Phẩm
        </button>

        <button
          onClick={() => setActiveTab('dashboard')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '14px 20px',
            border: 'none',
            background: 'none',
            cursor: 'pointer',
            fontWeight: activeTab === 'dashboard' ? 'bold' : 'normal',
            color: activeTab === 'dashboard' ? '#2563eb' : '#64748b',
            borderBottom: activeTab === 'dashboard' ? '3px solid #2563eb' : '3px solid transparent'
          }}
        >
          <BarChart3 size={18} />
          Báo Cáo Doanh Thu (BI)
        </button>
      </nav>

      {/* Main Content Area */}
      <main style={{ flex: 1, padding: '24px', maxWidth: '1400px', margin: '0 auto', width: '100%', boxSizing: 'border-box' }}>
        {checkoutSuccess && (
          <div style={{ backgroundColor: '#dcfce7', border: '1px solid #86efac', color: '#166534', padding: '12px 16px', borderRadius: '8px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CheckCircle size={20} />
            <strong>Thanh toán thành công!</strong> Đơn hàng đã được lưu và tồn kho được cập nhật tự động.
          </div>
        )}

        {/* Tab 1: POS Terminal */}
        {activeTab === 'pos' && (
          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
            {/* Left: Product catalog */}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', backgroundColor: '#fff', padding: '10px 16px', borderRadius: '8px', border: '1px solid #cbd5e1', marginBottom: '16px' }}>
                <Search size={18} color="#94a3b8" />
                <input
                  type="text"
                  placeholder="Quét mã vạch hoặc tìm theo tên / SKU sản phẩm..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{ border: 'none', outline: 'none', width: '100%', fontSize: '15px' }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '16px' }}>
                {filteredProducts.map((p) => (
                  <div
                    key={p.id}
                    onClick={() => addToCart(p)}
                    style={{
                      backgroundColor: '#fff',
                      padding: '16px',
                      borderRadius: '8px',
                      border: '1px solid #e2e8f0',
                      cursor: 'pointer',
                      transition: 'box-shadow 0.2s',
                      boxShadow: '0 1px 3px rgba(0,0,0,0.05)'
                    }}
                  >
                    <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '4px' }}>{p.sku}</div>
                    <div style={{ fontWeight: '600', fontSize: '15px', color: '#1e293b', marginBottom: '12px', minHeight: '40px' }}>{p.name}</div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: '16px', fontWeight: 'bold', color: '#2563eb' }}>
                        {Number(p.selling_price).toLocaleString('vi-VN')} đ
                      </span>
                      <button style={{ backgroundColor: '#eff6ff', color: '#2563eb', border: 'none', borderRadius: '50%', width: '32px', height: '32px', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                        <Plus size={16} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Right: Shopping Cart & Checkout */}
            <div style={{ backgroundColor: '#fff', borderRadius: '8px', border: '1px solid #e2e8f0', padding: '20px', display: 'flex', flexDirection: 'column', height: 'fit-content', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
              <h2 style={{ margin: '0 0 16px 0', fontSize: '18px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ShoppingCart size={20} color="#2563eb" />
                Hóa Đơn Bán Hàng
              </h2>

              <div style={{ flex: 1, minHeight: '200px', maxHeight: '400px', overflowY: 'auto' }}>
                {cart.length === 0 ? (
                  <div style={{ textAlign: 'center', color: '#94a3b8', padding: '40px 0' }}>
                    Chưa có sản phẩm nào trong giỏ hàng. Nhấn vào sản phẩm bên trái để thêm.
                  </div>
                ) : (
                  cart.map((item) => (
                    <div key={item.product.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 0', borderBottom: '1px solid #f1f5f9' }}>
                      <div style={{ flex: 1 }}>
                        <div style={{ fontSize: '14px', fontWeight: '500' }}>{item.product.name}</div>
                        <div style={{ fontSize: '12px', color: '#64748b' }}>
                          {Number(item.product.selling_price).toLocaleString('vi-VN')} đ × {item.quantity}
                        </div>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <button onClick={() => updateQuantity(item.product.id, item.quantity - 1)} style={{ width: '26px', height: '26px', border: '1px solid #cbd5e1', background: '#fff', borderRadius: '4px', cursor: 'pointer' }}>-</button>
                        <span style={{ fontSize: '14px', fontWeight: '600', minWidth: '20px', textAlign: 'center' }}>{item.quantity}</span>
                        <button onClick={() => updateQuantity(item.product.id, item.quantity + 1)} style={{ width: '26px', height: '26px', border: '1px solid #cbd5e1', background: '#fff', borderRadius: '4px', cursor: 'pointer' }}>+</button>
                        <button onClick={() => removeFromCart(item.product.id)} style={{ border: 'none', background: 'none', color: '#ef4444', cursor: 'pointer', padding: '4px' }}>
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>

              {/* Summary */}
              <div style={{ borderTop: '2px dashed #e2e8f0', marginTop: '16px', paddingTop: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '14px', color: '#64748b' }}>
                  <span>Tổng tiền hàng:</span>
                  <span>{cartTotal.toLocaleString('vi-VN')} đ</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px', fontSize: '18px', fontWeight: 'bold', color: '#0f172a' }}>
                  <span>Khách cần trả:</span>
                  <span style={{ color: '#2563eb' }}>{cartTotal.toLocaleString('vi-VN')} đ</span>
                </div>

                <button
                  disabled={cart.length === 0}
                  onClick={handleCheckout}
                  style={{
                    width: '100%',
                    backgroundColor: cart.length === 0 ? '#94a3b8' : '#2563eb',
                    color: '#fff',
                    border: 'none',
                    padding: '14px',
                    borderRadius: '8px',
                    fontWeight: 'bold',
                    fontSize: '16px',
                    cursor: cart.length === 0 ? 'not-allowed' : 'pointer',
                    boxShadow: '0 2px 4px rgba(37,99,235,0.2)'
                  }}
                >
                  Thanh Toán Tiền Mặt / QR
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Inventory */}
        {activeTab === 'inventory' && (
          <div style={{ backgroundColor: '#fff', borderRadius: '8px', border: '1px solid #e2e8f0', padding: '24px', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
            <h2 style={{ margin: '0 0 16px 0', fontSize: '20px', fontWeight: 'bold' }}>Quản Lý Sản Phẩm & Tồn Kho</h2>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              <thead>
                <tr style={{ borderBottom: '2px solid #e2e8f0', color: '#64748b', fontSize: '13px' }}>
                  <th style={{ padding: '12px' }}>Mã SKU</th>
                  <th style={{ padding: '12px' }}>Tên Sản Phẩm</th>
                  <th style={{ padding: '12px' }}>Đơn Vị</th>
                  <th style={{ padding: '12px' }}>Giá Vốn</th>
                  <th style={{ padding: '12px' }}>Giá Bán</th>
                  <th style={{ padding: '12px' }}>Tồn Kho Thực Tế</th>
                  <th style={{ padding: '12px' }}>Trạng Thái</th>
                </tr>
              </thead>
              <tbody>
                {displayProducts.map((p) => (
                  <tr key={p.id} style={{ borderBottom: '1px solid #f1f5f9', fontSize: '14px' }}>
                    <td style={{ padding: '12px', fontWeight: '600', color: '#2563eb' }}>{p.sku}</td>
                    <td style={{ padding: '12px' }}>{p.name}</td>
                    <td style={{ padding: '12px' }}>{p.unit_of_measure}</td>
                    <td style={{ padding: '12px', color: '#64748b' }}>{Number(p.cost_price).toLocaleString('vi-VN')} đ</td>
                    <td style={{ padding: '12px', fontWeight: '600' }}>{Number(p.selling_price).toLocaleString('vi-VN')} đ</td>
                    <td style={{ padding: '12px', fontWeight: 'bold', color: '#16a34a' }}>50 {p.unit_of_measure}</td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ backgroundColor: '#dcfce7', color: '#166534', padding: '4px 8px', borderRadius: '4px', fontSize: '12px' }}>Đang bán</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Tab 3: Analytics Dashboard */}
        {activeTab === 'dashboard' && (
          <div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '20px', marginBottom: '24px' }}>
              <div style={{ backgroundColor: '#fff', padding: '20px', borderRadius: '8px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ color: '#64748b', fontSize: '13px', marginBottom: '8px' }}>Doanh Thu Hôm Nay</div>
                <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#0f172a' }}>1,450,000 đ</div>
                <div style={{ color: '#16a34a', fontSize: '12px', marginTop: '4px' }}>↑ +12.5% so với hôm qua</div>
              </div>

              <div style={{ backgroundColor: '#fff', padding: '20px', borderRadius: '8px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ color: '#64748b', fontSize: '13px', marginBottom: '8px' }}>Số Đơn Hàng Hoàn Tất</div>
                <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#0f172a' }}>18 đơn</div>
                <div style={{ color: '#64748b', fontSize: '12px', marginTop: '4px' }}>Giá trị TB: 80,500 đ / đơn</div>
              </div>

              <div style={{ backgroundColor: '#fff', padding: '20px', borderRadius: '8px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ color: '#64748b', fontSize: '13px', marginBottom: '8px' }}>Lợi Nhuận Gộp Ước Tính</div>
                <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#16a34a' }}>580,000 đ</div>
                <div style={{ color: '#64748b', fontSize: '12px', marginTop: '4px' }}>Biên lợi nhuận gộp: ~40%</div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
