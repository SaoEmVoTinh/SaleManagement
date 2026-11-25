import { useEffect, useMemo, useState, type FormEvent } from 'react';
import axios from 'axios';
import {
  ArrowUpRight,
  BarChart3,
  Boxes,
  CheckCircle2,
  CircleAlert,
  Database,
  KeyRound,
  LayoutDashboard,
  LoaderCircle,
  LogOut,
  Menu,
  MapPin,
  Minus,
  Package,
  Pencil,
  Plus,
  ReceiptText,
  RefreshCw,
  Search,
  ShieldCheck,
  ShoppingCart,
  SlidersHorizontal,
  Store,
  Tag,
  Trash2,
  Truck,
  UserRound,
  UserPlus,
  Users,
  X,
  type LucideIcon,
} from 'lucide-react';
import { OrdersPage } from './pages/OrdersPage';
import { PurchasingPage } from './pages/PurchasingPage';
import { WarehousePage } from './pages/WarehousePage';
import './App.css';

type Page = 'dashboard' | 'pos' | 'orders' | 'products' | 'categories' | 'inventory' | 'purchasing' | 'customers' | 'warehouse' | 'staff' | 'profile';
type PaymentMethod = 'CASH' | 'CREDIT_CARD' | 'DEBIT_CARD' | 'BANK_TRANSFER';

const PAGE_OPTIONS: { id: Page; label: string; icon: LucideIcon }[] = [
  { id: 'dashboard', label: 'Tổng quan', icon: LayoutDashboard },
  { id: 'pos', label: 'Bán hàng (POS)', icon: ShoppingCart },
  { id: 'orders', label: 'Tra cứu hóa đơn', icon: ReceiptText },
  { id: 'products', label: 'Sản phẩm', icon: Package },
  { id: 'categories', label: 'Danh mục', icon: Tag },
  { id: 'inventory', label: 'Tra cứu tồn kho', icon: Boxes },
  { id: 'purchasing', label: 'Nhập hàng & NCC', icon: Truck },
  { id: 'customers', label: 'Tra cứu khách hàng', icon: Users },
  { id: 'warehouse', label: 'Data Warehouse', icon: Database },
  { id: 'staff', label: 'Tài khoản nhân viên', icon: UserPlus },
  { id: 'profile', label: 'Hồ sơ cá nhân', icon: UserRound },
];

function pagesForRole(role?: string): Page[] {
  switch (role) {
    case 'ADMIN':
      return ['dashboard', 'pos', 'orders', 'products', 'categories', 'inventory', 'purchasing', 'customers', 'warehouse', 'staff', 'profile'];
    case 'STORE_MANAGER':
      return ['dashboard', 'pos', 'orders', 'products', 'categories', 'inventory', 'purchasing', 'customers', 'warehouse', 'profile'];
    case 'CASHIER':
      return ['pos', 'orders', 'inventory', 'customers', 'profile'];
    case 'WAREHOUSE_STAFF':
      return ['inventory', 'purchasing', 'profile'];
    case 'DATA_ANALYST':
      return ['dashboard', 'warehouse', 'profile'];
    default:
      return ['profile'];
  }
}

function landingPageForRole(role?: string): Page {
  return pagesForRole(role)[0] ?? 'profile';
}

interface User {
  id: string;
  username: string;
  full_name: string;
  email: string;
  role_id: string;
  is_active: boolean;
  role?: { name: string };
}

interface CustomerRecord {
  id: string;
  code: string;
  full_name: string;
  email?: string | null;
  phone?: string | null;
  tier: string;
  loyalty_points: number;
  is_active: boolean;
}

interface StaffRole {
  id: string;
  name: string;
}

interface StaffCreatePayload {
  username: string;
  email: string;
  full_name: string;
  role_id: string;
  password: string;
  is_active: boolean;
}

interface Product {
  id: string;
  sku: string;
  barcode?: string | null;
  name: string;
  category_id?: string | null;
  category?: Category | null;
  description?: string | null;
  unit_of_measure: string;
  cost_price: string | number;
  selling_price: string | number;
  tax_rate: string | number;
  is_active: boolean;
}

interface Category {
  id: string;
  name: string;
  description?: string | null;
  is_active: boolean;
}

interface StorageLocation {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
}

interface InventoryRecord {
  id: string;
  product_id: string;
  location_id: string;
  quantity_on_hand: number;
  quantity_available: number;
  reorder_point: number;
  location?: StorageLocation | null;
}

interface SalesOrderResult {
  order_number: string;
  total_amount: string | number;
}

interface DashboardMetrics {
  today_revenue: string | number;
  today_orders_count: number;
  today_gross_profit: string | number;
  average_order_value: string | number;
  total_products_count: number;
  low_stock_alerts_count: number;
  total_customers_count: number;
}

interface TopProduct {
  product_id: string;
  sku: string;
  name: string;
  units_sold: number;
  total_revenue: string | number;
  gross_margin_pct: string | number;
}

interface ProductWrite {
  sku: string;
  barcode: string | null;
  name: string;
  category_id: string | null;
  description: string | null;
  unit_of_measure: string;
  cost_price: string;
  selling_price: string;
  tax_rate: string;
}

interface ErrorPayload {
  detail?: string | { msg?: string }[];
}

const TOKEN_KEY = 'retail_access_token';
const AUTH_EXPIRED_EVENT = 'retail-auth-expired';

const api = axios.create({ baseURL: '/api/v1' });

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      sessionStorage.removeItem(TOKEN_KEY);
      window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
    }
    return Promise.reject(error);
  },
);

function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<ErrorPayload>(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map((item) => item.msg ?? 'Dữ liệu không hợp lệ').join(', ');
    if (!error.response) return 'Không kết nối được API. Kiểm tra backend tại cổng 8000.';
    return `Yêu cầu thất bại (${error.response.status}).`;
  }
  return error instanceof Error ? error.message : 'Đã xảy ra lỗi không xác định.';
}

function formatCurrency(value: number | string): string {
  const amount = Number(value);
  return `${Number.isFinite(amount) ? amount.toLocaleString('vi-VN') : '0'} ₫`;
}

function StatCard({
  icon: Icon,
  label,
  value,
  accent,
  note,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
  accent: string;
  note: string;
}) {
  return (
    <article className="stat-card">
      <div className={`stat-icon ${accent}`}><Icon size={20} /></div>
      <p className="stat-label">{label}</p>
      <strong className="stat-value">{value}</strong>
      <span className="stat-note">{note}</span>
    </article>
  );
}

function ProductDialog({
  product,
  categories,
  onClose,
  onSave,
}: {
  product: Product | null;
  categories: Category[];
  onClose: () => void;
  onSave: (payload: ProductWrite) => Promise<void>;
}) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    sku: product?.sku ?? '',
    barcode: product?.barcode ?? '',
    name: product?.name ?? '',
    category_id: product?.category_id ?? '',
    description: product?.description ?? '',
    unit_of_measure: product?.unit_of_measure ?? 'unit',
    cost_price: String(product?.cost_price ?? '0'),
    selling_price: String(product?.selling_price ?? '0'),
    tax_rate: String(product?.tax_rate ?? '0'),
  });

  const setField = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    try {
      await onSave({
        sku: form.sku.trim(),
        barcode: form.barcode.trim() || null,
        name: form.name.trim(),
        category_id: form.category_id || null,
        description: form.description.trim() || null,
        unit_of_measure: form.unit_of_measure.trim(),
        cost_price: form.cost_price,
        selling_price: form.selling_price,
        tax_rate: form.tax_rate,
      });
    } catch (saveError) {
      setError(getErrorMessage(saveError));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="product-dialog-title">
        <div className="modal-heading">
          <div>
            <span className="eyebrow">DANH MỤC HÀNG HÓA</span>
            <h2 id="product-dialog-title">{product ? 'Cập nhật sản phẩm' : 'Thêm sản phẩm mới'}</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Đóng">
            <X size={19} />
          </button>
        </div>
        <form className="form-grid" onSubmit={submit}>
          <label>Mã SKU<input required maxLength={64} value={form.sku} onChange={(event) => setField('sku', event.target.value)} /></label>
          <label>Mã vạch<input maxLength={64} value={form.barcode} onChange={(event) => setField('barcode', event.target.value)} /></label>
          <label className="field-wide">Tên sản phẩm<input required maxLength={200} value={form.name} onChange={(event) => setField('name', event.target.value)} /></label>
          <label>Danh mục
            <select value={form.category_id} onChange={(event) => setField('category_id', event.target.value)}>
              <option value="">Chưa phân loại</option>
              {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
            </select>
          </label>
          <label>Đơn vị<input required maxLength={20} value={form.unit_of_measure} onChange={(event) => setField('unit_of_measure', event.target.value)} /></label>
          <label>Giá vốn<input required type="number" min="0" step="0.01" value={form.cost_price} onChange={(event) => setField('cost_price', event.target.value)} /></label>
          <label>Giá bán<input required type="number" min="0" step="0.01" value={form.selling_price} onChange={(event) => setField('selling_price', event.target.value)} /></label>
          <label>Thuế suất (0–1)<input required type="number" min="0" max="1" step="0.0001" value={form.tax_rate} onChange={(event) => setField('tax_rate', event.target.value)} /></label>
          <label className="field-wide">Mô tả<textarea rows={3} value={form.description} onChange={(event) => setField('description', event.target.value)} /></label>
          {error && <div className="form-error field-wide"><CircleAlert size={16} />{error}</div>}
          <div className="modal-actions field-wide">
            <button className="button button-quiet" type="button" onClick={onClose}>Hủy</button>
            <button className="button button-primary" type="submit" disabled={saving}>
              {saving && <LoaderCircle className="spin" size={16} />}
              {product ? 'Lưu thay đổi' : 'Tạo sản phẩm'}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function CategoryDialog({
  category,
  onClose,
  onSave,
}: {
  category: Category | null;
  onClose: () => void;
  onSave: (payload: { name: string; description: string | null; is_active: boolean }) => Promise<void>;
}) {
  const [name, setName] = useState(category?.name ?? '');
  const [description, setDescription] = useState(category?.description ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    try {
      await onSave({ name: name.trim(), description: description.trim() || null, is_active: category?.is_active ?? true });
    } catch (saveError) {
      setError(getErrorMessage(saveError));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="modal-card modal-card-compact" role="dialog" aria-modal="true" aria-labelledby="category-dialog-title">
        <div className="modal-heading">
          <div>
            <span className="eyebrow">PHÂN LOẠI SẢN PHẨM</span>
            <h2 id="category-dialog-title">{category ? 'Sửa danh mục' : 'Tạo danh mục'}</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Đóng"><X size={19} /></button>
        </div>
        <form className="form-grid" onSubmit={submit}>
          <label className="field-wide">Tên danh mục<input required maxLength={100} value={name} onChange={(event) => setName(event.target.value)} /></label>
          <label className="field-wide">Mô tả<textarea rows={3} maxLength={255} value={description} onChange={(event) => setDescription(event.target.value)} /></label>
          {error && <div className="form-error field-wide"><CircleAlert size={16} />{error}</div>}
          <div className="modal-actions field-wide">
            <button className="button button-quiet" type="button" onClick={onClose}>Hủy</button>
            <button className="button button-primary" type="submit" disabled={saving}>
              {saving && <LoaderCircle className="spin" size={16} />}
              {category ? 'Lưu thay đổi' : 'Tạo danh mục'}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function StaffDialog({
  roles,
  onClose,
  onSave,
}: {
  roles: StaffRole[];
  onClose: () => void;
  onSave: (payload: StaffCreatePayload) => Promise<void>;
}) {
  const availableRoles = roles.filter((role) => role.name !== 'ADMIN');
  const [form, setForm] = useState({
    username: '',
    email: '',
    full_name: '',
    role_id: availableRoles[0]?.id ?? '',
    password: '',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const setField = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    try {
      await onSave({ ...form, username: form.username.trim(), full_name: form.full_name.trim(), email: form.email.trim(), is_active: true });
    } catch (saveError) {
      setError(getErrorMessage(saveError));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="modal-card modal-card-compact" role="dialog" aria-modal="true" aria-labelledby="staff-dialog-title">
        <div className="modal-heading">
          <div>
            <span className="eyebrow">QUẢN LÝ TÀI KHOẢN</span>
            <h2 id="staff-dialog-title">Tạo tài khoản nhân viên</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Đóng"><X size={19} /></button>
        </div>
        <form className="form-grid" onSubmit={(event) => void submit(event)}>
          <label>Họ và tên<input required maxLength={100} value={form.full_name} onChange={(event) => setField('full_name', event.target.value)} /></label>
          <label>Tên đăng nhập<input required minLength={3} maxLength={50} autoComplete="username" value={form.username} onChange={(event) => setField('username', event.target.value)} /></label>
          <label className="field-wide">Email<input required type="email" autoComplete="email" value={form.email} onChange={(event) => setField('email', event.target.value)} /></label>
          <label className="field-wide">Vai trò<select required value={form.role_id} onChange={(event) => setField('role_id', event.target.value)}>
            {availableRoles.map((role) => <option key={role.id} value={role.id}>{role.name}</option>)}
          </select></label>
          <label className="field-wide">Mật khẩu ban đầu<input required type="password" minLength={6} maxLength={128} autoComplete="new-password" value={form.password} onChange={(event) => setField('password', event.target.value)} /></label>
          <p className="field-wide role-description">Nhân viên có thể đổi mật khẩu sau khi đăng nhập.</p>
          {error && <div className="form-error field-wide"><CircleAlert size={16} />{error}</div>}
          <div className="modal-actions field-wide">
            <button className="button button-quiet" type="button" onClick={onClose}>Hủy</button>
            <button className="button button-primary" type="submit" disabled={saving || availableRoles.length === 0}>
              {saving && <LoaderCircle className="spin" size={16} />}
              Tạo tài khoản
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function StockDialog({
  product,
  records,
  loading,
  onClose,
}: {
  product: Product;
  records: InventoryRecord[];
  loading: boolean;
  onClose: () => void;
}) {
  return (
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="modal-card stock-dialog" role="dialog" aria-modal="true" aria-labelledby="stock-dialog-title">
        <div className="modal-heading">
          <div>
            <span className="eyebrow">TRA CỨU TỒN KHO</span>
            <h2 id="stock-dialog-title">{product.name}</h2>
            <p className="dialog-subtitle">{product.sku}</p>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Đóng"><X size={19} /></button>
        </div>
        {loading ? (
          <div className="loading-line"><LoaderCircle className="spin" size={17} /> Đang tải số lượng tồn...</div>
        ) : records.length === 0 ? (
          <div className="empty-state">Chưa có tồn kho được ghi nhận cho sản phẩm này.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>KHO</th><th>MÃ KHO</th><th>ĐANG CÓ</th><th>CÓ THỂ BÁN</th><th>ĐIỂM ĐẶT HÀNG</th></tr></thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td>{record.location?.name ?? 'Kho hàng'}</td>
                    <td>{record.location?.code ?? record.location_id.slice(0, 8)}</td>
                    <td>{record.quantity_on_hand.toLocaleString('vi-VN')}</td>
                    <td className="price-cell">{record.quantity_available.toLocaleString('vi-VN')}</td>
                    <td>{record.reorder_point.toLocaleString('vi-VN')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="modal-actions"><button className="button button-quiet" type="button" onClick={onClose}>Đóng</button></div>
      </section>
    </div>
  );
}

function StockAdjustDialog({
  products,
  locations,
  onClose,
  onSaved,
}: {
  products: Product[];
  locations: StorageLocation[];
  onClose: () => void;
  onSaved: (msg: string) => void;
}) {
  const [productId, setProductId] = useState(products[0]?.id ?? '');
  const [locationId, setLocationId] = useState(locations[0]?.id ?? '');
  const [adjustmentType, setAdjustmentType] = useState<'RECEIPT' | 'ADJUSTMENT' | 'WRITE_OFF'>('ADJUSTMENT');
  const [quantityChange, setQuantityChange] = useState(1);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await api.post('/inventory/adjust', {
        product_id: productId,
        location_id: locationId,
        adjustment_type: adjustmentType,
        quantity_change: Number(quantityChange),
        reason: reason.trim(),
      });
      onSaved('Đã cập nhật điều chỉnh tồn kho thành công.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <form className="modal-card" onSubmit={(e) => void handleSubmit(e)} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div><span className="eyebrow">KHO HÀNG</span><h2>Điều chỉnh tồn kho</h2></div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Đóng"><X size={18} /></button>
        </div>
        {error && <div className="inline-alert error"><CircleAlert size={16} /><span>{error}</span></div>}
        <div className="form-grid">
          <label className="span-2">Sản phẩm *
            <select value={productId} onChange={(e) => setProductId(e.target.value)} required>
              {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>)}
            </select>
          </label>
          <label>Kho hàng *
            <select value={locationId} onChange={(e) => setLocationId(e.target.value)} required>
              {locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}
            </select>
          </label>
          <label>Loại điều chỉnh *
            <select value={adjustmentType} onChange={(e) => setAdjustmentType(e.target.value as 'RECEIPT' | 'ADJUSTMENT' | 'WRITE_OFF')}>
              <option value="ADJUSTMENT">Kiểm kê điều chỉnh</option>
              <option value="RECEIPT">Nhập bổ sung</option>
              <option value="WRITE_OFF">Xuất hủy / Hư hỏng</option>
            </select>
          </label>
          <label>Số lượng thay đổi (+ / -) *
            <input type="number" required value={quantityChange} onChange={(e) => setQuantityChange(Number(e.target.value))} />
          </label>
          <label>Lý do điều chỉnh *
            <input required minLength={3} placeholder="Kiểm kê cuối ngày..." value={reason} onChange={(e) => setReason(e.target.value)} />
          </label>
        </div>
        <div className="modal-actions">
          <button className="button button-quiet" type="button" onClick={onClose}>Hủy</button>
          <button className="button button-primary" type="submit" disabled={busy}>
            {busy && <LoaderCircle className="spin" size={16} />} Xác nhận
          </button>
        </div>
      </form>
    </div>
  );
}

function CustomerCreateDialog({
  initialPhone = '',
  onClose,
  onSaved,
}: {
  initialPhone?: string;
  onClose: () => void;
  onSaved: (msg: string, created?: CustomerRecord) => void;
}) {
  const [code, setCode] = useState(() => `CUST-${Math.floor(1000 + Math.random() * 9000)}`);
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phone, setPhone] = useState(initialPhone);
  const [email, setEmail] = useState('');
  const [tier, setTier] = useState('BRONZE');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const res = await api.post<CustomerRecord>('/customers', {
        code: code.trim(),
        first_name: firstName.trim(),
        last_name: lastName.trim(),
        phone: phone.trim() || null,
        email: email.trim() || null,
        tier,
      });
      onSaved(`Đã thêm khách hàng ${firstName.trim()} ${lastName.trim()}.`, res.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <form className="modal-card" onSubmit={(e) => void handleSubmit(e)} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div><span className="eyebrow">KHÁCH HÀNG (CRM)</span><h2>Thêm khách hàng mới</h2></div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Đóng"><X size={18} /></button>
        </div>
        {error && <div className="inline-alert error"><CircleAlert size={16} /><span>{error}</span></div>}
        <div className="form-grid">
          <label>Mã KH *<input required minLength={2} placeholder="CUST-005" value={code} onChange={(e) => setCode(e.target.value)} /></label>
          <label>Hạng thành viên<select value={tier} onChange={(e) => setTier(e.target.value)}><option value="BRONZE">BRONZE</option><option value="SILVER">SILVER</option><option value="GOLD">GOLD</option><option value="PLATINUM">PLATINUM</option></select></label>
          <label>Tên *<input required value={firstName} onChange={(e) => setFirstName(e.target.value)} /></label>
          <label>Họ *<input required value={lastName} onChange={(e) => setLastName(e.target.value)} /></label>
          <label>Số điện thoại<input value={phone} onChange={(e) => setPhone(e.target.value)} /></label>
          <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        </div>
        <div className="modal-actions">
          <button className="button button-quiet" type="button" onClick={onClose}>Hủy</button>
          <button className="button button-primary" type="submit" disabled={busy}>
            {busy && <LoaderCircle className="spin" size={16} />} Lưu khách hàng
          </button>
        </div>
      </form>
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState<User | null>(null);
  const [page, setPage] = useState<Page>('dashboard');
  const [loginName, setLoginName] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  const [loginBusy, setLoginBusy] = useState(false);
  const [pageError, setPageError] = useState('');
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [search, setSearch] = useState('');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [topProducts, setTopProducts] = useState<TopProduct[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [customers, setCustomers] = useState<CustomerRecord[]>([]);
  const [customerTotal, setCustomerTotal] = useState(0);
  const [customerSearchInput, setCustomerSearchInput] = useState('');
  const [customerSearch, setCustomerSearch] = useState('');
  const [customerSkip, setCustomerSkip] = useState(0);
  const [staffUsers, setStaffUsers] = useState<User[]>([]);
  const [staffRoles, setStaffRoles] = useState<StaffRole[]>([]);
  const [locations, setLocations] = useState<StorageLocation[]>([]);
  const [lowStock, setLowStock] = useState<InventoryRecord[]>([]);
  const [stockProduct, setStockProduct] = useState<Product | null>(null);
  const [stockRecords, setStockRecords] = useState<InventoryRecord[]>([]);
  const [stockLoading, setStockLoading] = useState(false);
  const [selectedLocationId, setSelectedLocationId] = useState('');
  const [posCustomerPhone, setPosCustomerPhone] = useState('');
  const [posMatchedCustomer, setPosMatchedCustomer] = useState<CustomerRecord | null>(null);
  const [posCustomerNotFound, setPosCustomerNotFound] = useState(false);
  const [posLookupBusy, setPosLookupBusy] = useState(false);
  const [cart, setCart] = useState<Record<string, number>>({});
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('CASH');
  const [checkoutBusy, setCheckoutBusy] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [profileBusy, setProfileBusy] = useState(false);
  const [productDialog, setProductDialog] = useState<Product | null | undefined>();
  const [categoryDialog, setCategoryDialog] = useState<Category | null | undefined>();
  const [staffDialog, setStaffDialog] = useState(false);
  const [adjustDialog, setAdjustDialog] = useState(false);
  const [customerDialog, setCustomerDialog] = useState(false);

  useEffect(() => {
    const expireSession = () => {
      setToken(null);
      setUser(null);
      setPageError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.');
    };
    window.addEventListener(AUTH_EXPIRED_EVENT, expireSession);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, expireSession);
  }, []);

  useEffect(() => {
    const closeMenuOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileMenuOpen(false);
    };
    const closeMenuOnResize = () => {
      if (window.innerWidth > 760) setMobileMenuOpen(false);
    };
    window.addEventListener('keydown', closeMenuOnEscape);
    window.addEventListener('resize', closeMenuOnResize);
    return () => {
      window.removeEventListener('keydown', closeMenuOnEscape);
      window.removeEventListener('resize', closeMenuOnResize);
    };
  }, []);

  useEffect(() => {
    if (!token) return;
    let active = true;
    api.get<User>('/auth/me')
      .then((response) => {
        if (active) {
          setUser(response.data);
          setPage(landingPageForRole(response.data.role?.name));
          setPageError('');
        }
      })
      .catch((error: unknown) => {
        if (active) setPageError(getErrorMessage(error));
      });
    return () => { active = false; };
  }, [token]);

  useEffect(() => {
    if (!token || !user) return;
    let active = true;
    const loadPage = async () => {
      setLoading(true);
      setPageError('');
      try {
        if (page === 'dashboard') {
          const [dashboardResponse, topProductsResponse] = await Promise.all([
            api.get<DashboardMetrics>('/analytics/dashboard'),
            api.get<TopProduct[]>('/analytics/top-products', { params: { limit: 5 } }),
          ]);
          if (active) {
            setMetrics(dashboardResponse.data);
            setTopProducts(topProductsResponse.data);
          }
        } else if (page === 'products') {
          const [productResponse, categoryResponse] = await Promise.all([
            api.get<{ items: Product[]; total: number }>('/products', { params: { limit: 100 } }),
            api.get<Category[]>('/categories'),
          ]);
          if (active) {
            setProducts(productResponse.data.items);
            setCategories(categoryResponse.data);
          }
        } else if (page === 'categories') {
          const response = await api.get<Category[]>('/categories');
          if (active) setCategories(response.data);
        } else if (page === 'customers') {
          const response = await api.get<{ items: CustomerRecord[]; total: number }>('/customers', {
            params: { skip: customerSkip, limit: 50, search: customerSearch || undefined },
          });
          if (active) {
            setCustomers(response.data.items);
            setCustomerTotal(response.data.total);
          }
        } else if (page === 'staff') {
          const [userResponse, roleResponse] = await Promise.all([
            api.get<{ items: User[]; total: number }>('/users', { params: { limit: 100 } }),
            api.get<StaffRole[]>('/users/roles'),
          ]);
          if (active) {
            setStaffUsers(userResponse.data.items.filter((item) => item.role?.name !== 'ADMIN'));
            setStaffRoles(roleResponse.data.filter((role) => role.name !== 'ADMIN'));
          }
        } else if (page === 'pos') {
          const [productResponse, locationResponse, customerResponse] = await Promise.all([
            api.get<{ items: Product[]; total: number }>('/products', { params: { limit: 100 } }),
            api.get<StorageLocation[]>('/inventory/locations'),
            api.get<{ items: CustomerRecord[]; total: number }>('/customers', { params: { limit: 100 } }),
          ]);
          if (active) {
            setProducts(productResponse.data.items.filter((product) => product.is_active));
            setLocations(locationResponse.data);
            setCustomers(customerResponse.data.items.filter((c) => c.is_active));
            setSelectedLocationId((current) =>
              locationResponse.data.some((location) => location.id === current)
                ? current
                : locationResponse.data[0]?.id ?? '',
            );
          }
        } else if (page === 'inventory' || page === 'orders' || page === 'purchasing') {
          const [productResponse, locationResponse, lowStockResponse] = await Promise.all([
            api.get<{ items: Product[]; total: number }>('/products', { params: { limit: 100 } }),
            api.get<StorageLocation[]>('/inventory/locations'),
            api.get<InventoryRecord[]>('/inventory/low-stock'),
          ]);
          if (active) {
            setProducts(productResponse.data.items.filter((product) => product.is_active));
            setLocations(locationResponse.data);
            setLowStock(lowStockResponse.data);
          }
        }
      } catch (error) {
        if (active) setPageError(getErrorMessage(error));
      } finally {
        if (active) setLoading(false);
      }
    };
    void loadPage();
    return () => { active = false; };
  }, [customerSearch, customerSkip, page, reloadKey, token, user]);

  const filteredProducts = useMemo(() => {
    const query = search.trim().toLocaleLowerCase('vi');
    if (!query) return products;
    return products.filter((product) =>
      `${product.name} ${product.sku} ${product.barcode ?? ''}`.toLocaleLowerCase('vi').includes(query),
    );
  }, [products, search]);

  const visiblePages = pagesForRole(user?.role?.name);
  const canManageProducts = visiblePages.includes('products');
  const cartItems = useMemo(
    () => products
      .filter((product) => (cart[product.id] ?? 0) > 0)
      .map((product) => ({ product, quantity: cart[product.id] })),
    [cart, products],
  );
  const cartTotal = cartItems.reduce(
    (total, item) => total + Number(item.product.selling_price) * item.quantity * (1 + Number(item.product.tax_rate)),
    0,
  );

  const login = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setLoginBusy(true);
    setLoginError('');
    try {
      const response = await api.post<{ access_token: string }>('/auth/login/json', {
        username: loginName.trim(),
        password: loginPassword,
      });
      sessionStorage.setItem(TOKEN_KEY, response.data.access_token);
      setToken(response.data.access_token);
      setLoginPassword('');
      setPageError('');
    } catch (error) {
      setLoginError(getErrorMessage(error));
    } finally {
      setLoginBusy(false);
    }
  };

  const logout = () => {
    sessionStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setMobileMenuOpen(false);
    setPage('dashboard');
    setProducts([]);
    setCategories([]);
    setCustomers([]);
    setCustomerTotal(0);
    setCustomerSearchInput('');
    setCustomerSearch('');
    setCustomerSkip(0);
    setStaffUsers([]);
    setStaffRoles([]);
    setLocations([]);
    setLowStock([]);
    setCart({});
    setMetrics(null);
    setPageError('');
    setNotice('');
  };

  const saveProduct = async (payload: ProductWrite) => {
    if (productDialog) {
      const response = await api.put<Product>(`/products/${productDialog.id}`, payload);
      setProducts((current) => current.map((item) => item.id === response.data.id ? response.data : item));
    } else {
      const response = await api.post<Product>('/products', payload);
      setProducts((current) => [response.data, ...current]);
    }
    setProductDialog(undefined);
    setNotice(productDialog ? 'Đã cập nhật sản phẩm.' : 'Đã tạo sản phẩm mới.');
  };

  const isAdmin = user?.role?.name === 'ADMIN';

  const deleteProduct = async (product: Product) => {
    if (!window.confirm(`Ngừng kinh doanh sản phẩm "${product.name}"?`)) return;
    try {
      await api.delete(`/products/${product.id}`);
      setProducts((current) => current.filter((item) => item.id !== product.id));
      setNotice('Đã ngừng kinh doanh sản phẩm.');
    } catch (error) {
      setPageError(getErrorMessage(error));
    }
  };

  const saveCategory = async (payload: { name: string; description: string | null; is_active: boolean }) => {
    if (categoryDialog) {
      const response = await api.put<Category>(`/categories/${categoryDialog.id}`, payload);
      setCategories((current) => current.map((item) => item.id === response.data.id ? response.data : item));
    } else {
      const response = await api.post<Category>('/categories', payload);
      setCategories((current) => [response.data, ...current]);
    }
    setCategoryDialog(undefined);
    setNotice(categoryDialog ? 'Đã cập nhật danh mục.' : 'Đã tạo danh mục mới.');
  };

  const deleteCategory = async (category: Category) => {
    if (!window.confirm(`Xóa danh mục "${category.name}"?`)) return;
    try {
      await api.delete(`/categories/${category.id}`);
      setCategories((current) => current.filter((item) => item.id !== category.id));
      setNotice(`Đã xóa danh mục "${category.name}".`);
    } catch (error) {
      setPageError(getErrorMessage(error));
    }
  };

  const deleteCustomer = async (customer: CustomerRecord) => {
    if (!window.confirm(`Xóa khách hàng "${customer.full_name}" (${customer.code})?`)) return;
    try {
      await api.delete(`/customers/${customer.id}`);
      setCustomers((current) => current.filter((item) => item.id !== customer.id));
      setCustomerTotal((current) => Math.max(0, current - 1));
      setNotice(`Đã xóa khách hàng "${customer.full_name}".`);
    } catch (error) {
      setPageError(getErrorMessage(error));
    }
  };

  const deleteStaffUser = async (staffUser: User) => {
    if (!window.confirm(`Xóa tài khoản nhân viên "${staffUser.full_name}" (${staffUser.username})?`)) return;
    try {
      await api.delete(`/users/${staffUser.id}`);
      setStaffUsers((current) => current.filter((item) => item.id !== staffUser.id));
      setNotice(`Đã xóa tài khoản "${staffUser.username}".`);
    } catch (error) {
      setPageError(getErrorMessage(error));
    }
  };

  const createStaff = async (payload: StaffCreatePayload) => {
    const response = await api.post<User>('/users', payload);
    setStaffUsers((current) => [response.data, ...current]);
    setStaffDialog(false);
    setNotice(`Đã tạo tài khoản ${response.data.username}.`);
  };

  const addToCart = (product: Product) => {
    setCart((current) => ({ ...current, [product.id]: (current[product.id] ?? 0) + 1 }));
    setNotice('');
  };

  const updateCartQuantity = (productId: string, quantity: number) => {
    setCart((current) => {
      const next = { ...current };
      if (quantity <= 0) delete next[productId];
      else next[productId] = quantity;
      return next;
    });
  };

  const lookupPosCustomerByPhone = async () => {
    const phone = posCustomerPhone.trim();
    if (!phone) {
      setPosMatchedCustomer(null);
      setPosCustomerNotFound(false);
      return;
    }
    setPosLookupBusy(true);
    setPageError('');
    try {
      const response = await api.get<CustomerRecord>('/customers/lookup', {
        params: { phone },
      });
      setPosMatchedCustomer(response.data);
      setPosCustomerNotFound(false);
    } catch (error) {
      const status = (error as { response?: { status?: number } })?.response?.status;
      if (status === 404) {
        setPosMatchedCustomer(null);
        setPosCustomerNotFound(true);
      } else {
        setPageError(getErrorMessage(error));
      }
    } finally {
      setPosLookupBusy(false);
    }
  };

  const checkout = async () => {
    if (!selectedLocationId) {
      setPageError('Chọn kho xuất hàng trước khi thanh toán.');
      return;
    }
    if (cartItems.length === 0) return;
    setCheckoutBusy(true);
    setPageError('');
    try {
      const response = await api.post<SalesOrderResult>('/sales/orders', {
        location_id: selectedLocationId,
        customer_id: posMatchedCustomer?.id ?? null,
        customer_phone: posMatchedCustomer ? null : (posCustomerPhone.trim() || null),
        payment_method: paymentMethod,
        items: cartItems.map(({ product, quantity }) => ({
          product_id: product.id,
          quantity,
          unit_price: String(product.selling_price),
          discount_pct: '0',
          tax_rate: String(product.tax_rate),
        })),
      });
      setCart({});
      setPosCustomerPhone('');
      setPosMatchedCustomer(null);
      setPosCustomerNotFound(false);
      setNotice(`Thanh toán thành công · ${response.data.order_number} · ${formatCurrency(response.data.total_amount)}`);
      setReloadKey((key) => key + 1);
    } catch (error) {
      setPageError(getErrorMessage(error));
    } finally {
      setCheckoutBusy(false);
    }
  };

  const showStock = async (product: Product) => {
    setStockProduct(product);
    setStockRecords([]);
    setStockLoading(true);
    try {
      const response = await api.get<InventoryRecord[]>(`/inventory/product/${product.id}`);
      setStockRecords(response.data);
    } catch (error) {
      setPageError(getErrorMessage(error));
      setStockProduct(null);
    } finally {
      setStockLoading(false);
    }
  };

  const changePassword = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setPageError('');
    setNotice('');
    if (newPassword !== confirmPassword) {
      setPageError('Mật khẩu mới và xác nhận mật khẩu không khớp.');
      return;
    }
    setProfileBusy(true);
    try {
      await api.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setNotice('Đã cập nhật mật khẩu.');
    } catch (error) {
      setPageError(getErrorMessage(error));
    } finally {
      setProfileBusy(false);
    }
  };

  const pageTitle = PAGE_OPTIONS.find((option) => option.id === page)?.label ?? 'Hồ sơ cá nhân';

  if (!token || !user) {
    return (
      <main className="login-page">
        <section className="login-card">
          <div className="login-brand"><span className="brand-mark"><Store size={23} /></span><span>RETAIL<span className="brand-accent">CORE</span></span></div>
          <div className="login-intro">
            <span className="eyebrow">STAFF & ADMIN PORTAL</span>
            <h1>Chào mừng trở lại</h1>
            <p>Đăng nhập để mở các công cụ phù hợp với vai trò của bạn.</p>
          </div>
          <form className="login-form" onSubmit={login}>
            <label>Tên đăng nhập<input autoComplete="username" required value={loginName} onChange={(event) => setLoginName(event.target.value)} /></label>
            <label>Mật khẩu<input autoComplete="current-password" required type="password" value={loginPassword} onChange={(event) => setLoginPassword(event.target.value)} /></label>
            {loginError && <div className="form-error"><CircleAlert size={16} />{loginError}</div>}
            {pageError && <div className="form-error"><CircleAlert size={16} />{pageError}</div>}
            <button className="button button-primary login-submit" type="submit" disabled={loginBusy}>
              {loginBusy && <LoaderCircle className="spin" size={17} />}
              Đăng nhập
            </button>
          </form>
          <div className="login-foot"><ShieldCheck size={16} /> Phiên đăng nhập được giữ trong tab hiện tại.</div>
        </section>
        <div className="login-decoration"><div className="decoration-orb orb-one" /><div className="decoration-orb orb-two" /><span>ENTERPRISE RETAIL<br />INTELLIGENCE</span></div>
      </main>
    );
  }

  return (
    <div className={mobileMenuOpen ? 'admin-shell mobile-menu-open' : 'admin-shell'}>
      {mobileMenuOpen && <button className="sidebar-backdrop" type="button" aria-label="Đóng menu" onClick={() => setMobileMenuOpen(false)} />}
      <aside className={mobileMenuOpen ? 'sidebar sidebar-open' : 'sidebar'}>
        <a className="brand" href="#" onClick={(event) => { event.preventDefault(); setPage(landingPageForRole(user.role?.name)); setMobileMenuOpen(false); }}>
          <span className="brand-mark"><Store size={22} /></span>
          <span>RETAIL<span className="brand-accent">CORE</span><small>STAFF & ADMIN</small></span>
        </a>
        <div className="sidebar-label">WORKSPACE</div>
        <nav className="side-nav" id="sidebar-nav" aria-label="Điều hướng chính">
          {visiblePages.map((pageId) => {
            const option = PAGE_OPTIONS.find((item) => item.id === pageId);
            if (!option) return null;
            const Icon = option.icon;
            return (
              <button key={pageId} className={page === pageId ? 'nav-item active' : 'nav-item'} onClick={() => { setPage(pageId); setMobileMenuOpen(false); }}>
                <Icon size={18} /> {option.label}
              </button>
            );
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="avatar">{(user.full_name || user.username).slice(0, 1).toUpperCase()}</div>
            <div className="user-copy"><strong>{user.full_name || user.username}</strong><span>{user.role?.name ?? 'Nhân viên'}</span></div>
            <button className="icon-button logout-button" type="button" onClick={logout} title="Đăng xuất" aria-label="Đăng xuất"><LogOut size={17} /></button>
          </div>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div className="topbar-title">
            <button className="icon-button mobile-menu-toggle" type="button" aria-label="Mở menu" aria-expanded={mobileMenuOpen} aria-controls="sidebar-nav" onClick={() => setMobileMenuOpen(true)}>
              <Menu size={20} />
            </button>
            <div>
              <span className="breadcrumb">CỬA HÀNG / {pageTitle.toLocaleUpperCase('vi')}</span>
              <h1>{pageTitle}</h1>
            </div>
          </div>
          <div className="topbar-actions">
            <span className="connection-pill"><span /> API đang hoạt động</span>
            <button className="icon-button refresh-button" type="button" onClick={() => setReloadKey((key) => key + 1)} title="Tải lại dữ liệu" aria-label="Tải lại dữ liệu"><RefreshCw size={17} /></button>
          </div>
        </header>

        <div className="content">
          {pageError && (
            <div className="alert alert-error"><CircleAlert size={18} /><span>{pageError}</span><button className="alert-close" onClick={() => setPageError('')} aria-label="Đóng"><X size={16} /></button></div>
          )}
          {notice && (
            <div className="alert alert-success"><ShieldCheck size={18} /><span>{notice}</span><button className="alert-close" onClick={() => setNotice('')} aria-label="Đóng"><X size={16} /></button></div>
          )}

          {loading && <div className="loading-line"><LoaderCircle className="spin" size={17} /> Đang tải dữ liệu từ hệ thống...</div>}

          {!loading && page === 'dashboard' && metrics && (
            <section className="dashboard-page">
              <div className="welcome-panel">
                <div>
                  <span className="eyebrow">BẢNG ĐIỀU KHIỂN</span>
                  <h2>Chào {user.full_name || user.username}, đây là tình hình hôm nay.</h2>
                  <p>Các chỉ số được lấy trực tiếp từ dữ liệu bán hàng của hệ thống.</p>
                </div>
                <div className="welcome-art"><BarChart3 size={42} /></div>
              </div>
              <div className="stats-grid">
                <StatCard icon={BarChart3} label="Doanh thu hôm nay" value={formatCurrency(metrics.today_revenue)} accent="blue" note="Tổng tiền đơn hàng trong ngày" />
                <StatCard icon={Package} label="Đơn hàng hôm nay" value={metrics.today_orders_count.toLocaleString('vi-VN')} accent="violet" note={`Trung bình ${formatCurrency(metrics.average_order_value)} / đơn`} />
                <StatCard icon={ArrowUpRight} label="Lợi nhuận gộp" value={formatCurrency(metrics.today_gross_profit)} accent="green" note="Tổng lợi nhuận trong ngày" />
                <StatCard icon={CircleAlert} label="Cảnh báo tồn kho" value={metrics.low_stock_alerts_count.toLocaleString('vi-VN')} accent="amber" note="Sản phẩm chạm ngưỡng đặt hàng" />
              </div>
              <div className="dashboard-lower">
                <section className="panel-card">
                  <div className="section-heading">
                    <div><span className="eyebrow">HIỆU SUẤT</span><h2>Sản phẩm bán chạy</h2></div>
                    {canManageProducts && <button className="text-button" onClick={() => setPage('products')}>Quản lý sản phẩm <ArrowUpRight size={15} /></button>}
                  </div>
                  {topProducts.length === 0 ? <div className="empty-state">Chưa có dữ liệu bán hàng.</div> : (
                    <div className="top-products">
                      {topProducts.map((item, index) => {
                        const maxRevenue = Math.max(...topProducts.map((product) => Number(product.total_revenue)), 1);
                        return (
                          <div className="top-product-row" key={item.product_id}>
                            <span className="rank">{String(index + 1).padStart(2, '0')}</span>
                            <div className="top-product-info">
                              <div className="top-product-title"><strong>{item.name}</strong><span>{item.sku} · {item.units_sold} đã bán</span></div>
                              <div className="bar-track"><span style={{ width: `${Math.max(4, Number(item.total_revenue) / maxRevenue * 100)}%` }} /></div>
                            </div>
                            <strong className="top-product-revenue">{formatCurrency(item.total_revenue)}</strong>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </section>
                <section className="summary-card">
                  <div className="summary-icon"><Package size={20} /></div>
                  <span className="eyebrow">DANH MỤC</span>
                  <strong className="summary-value">{metrics.total_products_count.toLocaleString('vi-VN')}</strong>
                  <span className="summary-label">Sản phẩm đang quản lý</span>
                  <div className="summary-divider" />
                  <span className="summary-label">Khách hàng</span>
                  <strong className="summary-secondary">{metrics.total_customers_count.toLocaleString('vi-VN')}</strong>
                  {canManageProducts && <button className="button button-light" onClick={() => setPage('products')}>Mở quản lý dữ liệu <ArrowUpRight size={15} /></button>}
                </section>
              </div>
            </section>
          )}

          {!loading && page === 'dashboard' && !metrics && !pageError && <div className="empty-state">Không có dữ liệu dashboard.</div>}

          {!loading && page === 'pos' && (
            <section className="pos-page">
              <div className="panel-card pos-catalog">
                <div className="section-heading">
                  <div><span className="eyebrow">QUẦY THU NGÂN</span><h2>Chọn sản phẩm</h2></div>
                  <span className="count-badge">{filteredProducts.length} mặt hàng</span>
                </div>
                <div className="pos-toolbar">
                  <label className="search-field"><Search size={17} /><input placeholder="Tìm tên, SKU hoặc mã vạch..." value={search} onChange={(event) => setSearch(event.target.value)} /></label>
                  <label className="location-select"><MapPin size={16} /><select value={selectedLocationId} onChange={(event) => setSelectedLocationId(event.target.value)} aria-label="Kho xuất hàng">
                    <option value="">Chọn kho xuất hàng</option>
                    {locations.map((location) => <option key={location.id} value={location.id}>{location.name}</option>)}
                  </select></label>
                </div>
                <div className="pos-product-grid">
                  {filteredProducts.map((product) => (
                    <button className="pos-product-card" type="button" key={product.id} onClick={() => addToCart(product)}>
                      <span className="product-thumb"><Package size={18} /></span>
                      <strong>{product.name}</strong>
                      <small>{product.sku}</small>
                      <span className="pos-product-bottom"><b>{formatCurrency(product.selling_price)}</b><span><Plus size={16} /></span></span>
                    </button>
                  ))}
                  {filteredProducts.length === 0 && <div className="empty-state">{search ? 'Không tìm thấy sản phẩm.' : 'Chưa có sản phẩm đang bán.'}</div>}
                </div>
              </div>
              <aside className="panel-card checkout-card">
                <div className="checkout-title"><span className="cart-icon"><ShoppingCart size={19} /></span><div><span className="eyebrow">ĐƠN HÀNG MỚI</span><h2>Giỏ hàng</h2></div><span className="count-badge">{cartItems.reduce((sum, item) => sum + item.quantity, 0)}</span></div>
                <div className="checkout-lines">
                  {cartItems.length === 0 ? <div className="cart-empty">Chọn sản phẩm để bắt đầu đơn hàng.</div> : cartItems.map(({ product, quantity }) => (
                    <div className="checkout-line" key={product.id}>
                      <div className="checkout-line-info"><strong>{product.name}</strong><span>{formatCurrency(product.selling_price)} / {product.unit_of_measure}</span></div>
                      <div className="quantity-control">
                        <button type="button" onClick={() => updateCartQuantity(product.id, quantity - 1)} aria-label="Giảm số lượng"><Minus size={13} /></button>
                        <span>{quantity}</span>
                        <button type="button" onClick={() => updateCartQuantity(product.id, quantity + 1)} aria-label="Tăng số lượng"><Plus size={13} /></button>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="checkout-summary">
                  <div><span>Tạm tính (gồm thuế)</span><strong>{formatCurrency(cartTotal)}</strong></div>
                  <div className="payment-select">
                    <span>Khách hàng (SĐT)</span>
                    <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                      <input
                        type="tel"
                        placeholder="Nhập SĐT khách (để trống = khách lẻ)"
                        value={posCustomerPhone}
                        onChange={(event) => {
                          setPosCustomerPhone(event.target.value);
                          if (posMatchedCustomer) setPosMatchedCustomer(null);
                          if (posCustomerNotFound) setPosCustomerNotFound(false);
                        }}
                        onKeyDown={(event) => {
                          if (event.key === 'Enter') {
                            event.preventDefault();
                            void lookupPosCustomerByPhone();
                          }
                        }}
                        onBlur={() => {
                          if (posCustomerPhone.trim() && !posMatchedCustomer) {
                            void lookupPosCustomerByPhone();
                          }
                        }}
                        style={{ flex: 1 }}
                      />
                      <button
                        type="button"
                        className="ghost"
                        disabled={posLookupBusy || !posCustomerPhone.trim()}
                        onClick={() => void lookupPosCustomerByPhone()}
                      >
                        {posLookupBusy ? '...' : 'Tìm'}
                      </button>
                    </div>
                    {posMatchedCustomer && (
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '0.35rem', padding: '0.35rem 0.5rem', borderRadius: '6px', background: 'var(--bg-soft, #f3f6f4)', fontSize: '0.85rem' }}>
                        <span>
                          <strong>{posMatchedCustomer.full_name}</strong> ({posMatchedCustomer.code}) · {posMatchedCustomer.tier} · {posMatchedCustomer.loyalty_points} điểm
                        </span>
                        <button
                          type="button"
                          className="ghost"
                          onClick={() => {
                            setPosCustomerPhone('');
                            setPosMatchedCustomer(null);
                            setPosCustomerNotFound(false);
                          }}
                        >
                          Xóa
                        </button>
                      </div>
                    )}
                    {posCustomerNotFound && posCustomerPhone.trim() && !posMatchedCustomer && (
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '0.35rem', fontSize: '0.85rem', color: 'var(--warn, #b45309)' }}>
                        <span>Chưa có khách với SĐT này.</span>
                        <button type="button" className="ghost" onClick={() => setCustomerDialog(true)}>
                          + Tạo nhanh KH
                        </button>
                      </div>
                    )}
                  </div>
                  <label className="payment-select"><span>Phương thức thanh toán</span><select value={paymentMethod} onChange={(event) => setPaymentMethod(event.target.value as PaymentMethod)}>
                    <option value="CASH">Tiền mặt</option>
                    <option value="CREDIT_CARD">Thẻ tín dụng</option>
                    <option value="DEBIT_CARD">Thẻ ghi nợ</option>
                    <option value="BANK_TRANSFER">Chuyển khoản</option>
                  </select></label>
                  <button className="button button-primary checkout-button" type="button" onClick={() => void checkout()} disabled={cartItems.length === 0 || checkoutBusy || !selectedLocationId}>
                    {checkoutBusy ? <LoaderCircle className="spin" size={17} /> : <CheckCircle2 size={17} />}
                    {checkoutBusy ? 'Đang xử lý...' : 'Thanh toán'}
                  </button>
                  {!selectedLocationId && <small className="checkout-hint">Chọn kho xuất hàng để tiếp tục.</small>}
                </div>
              </aside>
            </section>
          )}

          {!loading && page === 'inventory' && (
            <section className="employee-inventory-page">
              <div className="inventory-alert-card">
                <span className="inventory-alert-icon"><CircleAlert size={20} /></span>
                <div><span className="eyebrow">THEO DÕI TỒN KHO</span><strong>{lowStock.length} cảnh báo cần chú ý</strong><small>Số lượng đã chạm hoặc thấp hơn ngưỡng đặt hàng.</small></div>
                <span className="inventory-alert-count">{lowStock.length}</span>
              </div>
              {lowStock.length > 0 && (
                <section className="panel-card low-stock-panel">
                  <div className="section-heading"><div><span className="eyebrow">CẦN BỔ SUNG</span><h2>Sản phẩm tồn thấp</h2></div></div>
                  <div className="low-stock-list">
                    {lowStock.map((record) => (
                      <div className="low-stock-row" key={record.id}>
                        <span className="low-stock-dot" />
                        <div><strong>{products.find((product) => product.id === record.product_id)?.name ?? 'Sản phẩm'}</strong><small>{record.location?.name ?? 'Kho hàng'}</small></div>
                        <span className="low-stock-amount">{record.quantity_on_hand} còn lại <small>/ ngưỡng {record.reorder_point}</small></span>
                      </div>
                    ))}
                  </div>
                </section>
              )}
              <section className="panel-card data-panel">
                <div className="section-heading data-heading">
                  <div><span className="eyebrow">TRA CỨU</span><h2>Sản phẩm và tồn kho <span className="count-badge">{products.length}</span></h2></div>
                  <div className="data-actions" style={{ gap: '8px' }}>
                    <label className="search-field"><Search size={17} /><input placeholder="Tìm tên, SKU, mã vạch..." value={search} onChange={(event) => setSearch(event.target.value)} /></label>
                    <button className="button button-primary" type="button" onClick={() => setAdjustDialog(true)} disabled={products.length === 0 || locations.length === 0}>
                      <SlidersHorizontal size={16} /> Điều chỉnh tồn kho
                    </button>
                  </div>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>SẢN PHẨM</th><th>SKU</th><th>GIÁ BÁN</th><th>ĐƠN VỊ</th><th /></tr></thead>
                    <tbody>
                      {filteredProducts.map((product) => (
                        <tr key={product.id}>
                          <td><div className="product-cell"><span className="product-thumb"><Package size={17} /></span><span><strong>{product.name}</strong><small>{product.category?.name ?? 'Chưa phân loại'}</small></span></div></td>
                          <td><strong className="sku-text">{product.sku}</strong></td>
                          <td className="price-cell">{formatCurrency(product.selling_price)}</td>
                          <td>{product.unit_of_measure}</td>
                          <td><button className="button button-light stock-view-button" type="button" onClick={() => void showStock(product)}>Xem tồn kho</button></td>
                        </tr>
                      ))}
                      {filteredProducts.length === 0 && <tr><td colSpan={5}><div className="empty-state">Không tìm thấy sản phẩm.</div></td></tr>}
                    </tbody>
                  </table>
                </div>
              </section>
            </section>
          )}

          {!loading && page === 'orders' && (
            <OrdersPage
              locations={locations}
              isAdmin={isAdmin}
              onNotice={(msg) => setNotice(msg)}
              onError={(msg) => setPageError(msg)}
              onDataChanged={() => setReloadKey((k) => k + 1)}
            />
          )}

          {!loading && page === 'purchasing' && (
            <PurchasingPage
              products={products}
              locations={locations}
              isAdmin={isAdmin}
              onNotice={(msg) => setNotice(msg)}
              onError={(msg) => setPageError(msg)}
              onDataChanged={() => setReloadKey((k) => k + 1)}
            />
          )}

          {!loading && page === 'warehouse' && (
            <WarehousePage
              onNotice={(msg) => setNotice(msg)}
              onError={(msg) => setPageError(msg)}
            />
          )}

          {!loading && page === 'customers' && (
            <section className="panel-card data-panel">
              <div className="section-heading data-heading customer-heading">
                <div><span className="eyebrow">CRM</span><h2>Tra cứu khách hàng <span className="count-badge">{customerTotal}</span></h2></div>
                <form className="customer-search-form" onSubmit={(event) => {
                  event.preventDefault();
                  setCustomerSkip(0);
                  setCustomerSearch(customerSearchInput.trim());
                }}>
                  <label className="search-field"><Search size={17} /><input placeholder="Tên, mã, số điện thoại hoặc email..." value={customerSearchInput} onChange={(event) => setCustomerSearchInput(event.target.value)} /></label>
                  <button className="button button-primary" type="submit"><Search size={16} />Tra cứu</button>
                  {customerSearch && <button className="button button-quiet" type="button" onClick={() => {
                    setCustomerSearchInput('');
                    setCustomerSearch('');
                    setCustomerSkip(0);
                  }}>Xóa lọc</button>}
                  <button className="button button-primary" type="button" onClick={() => setCustomerDialog(true)}>
                    <Plus size={16} /> Thêm khách hàng
                  </button>
                </form>
              </div>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>MÃ KHÁCH HÀNG</th><th>HỌ VÀ TÊN</th><th>SỐ ĐIỆN THOẠI</th><th>EMAIL</th><th>HẠNG</th><th>ĐIỂM</th><th>TRẠNG THÁI</th>{isAdmin && <th />}</tr></thead>
                  <tbody>
                    {customers.map((customer) => (
                      <tr key={customer.id}>
                        <td><strong className="sku-text">{customer.code}</strong></td>
                        <td><strong>{customer.full_name}</strong></td>
                        <td>{customer.phone || '—'}</td>
                        <td>{customer.email || '—'}</td>
                        <td><span className="tier-badge">{customer.tier}</span></td>
                        <td>{customer.loyalty_points.toLocaleString('vi-VN')}</td>
                        <td><span className={customer.is_active ? 'status-badge status-active' : 'status-badge status-inactive'}>{customer.is_active ? 'Đang hoạt động' : 'Đã ngừng'}</span></td>
                        {isAdmin && (
                          <td>
                            <button className="icon-button danger-action" type="button" onClick={() => void deleteCustomer(customer)} aria-label={`Xóa ${customer.full_name}`} title="Xóa khách hàng"><Trash2 size={16} /></button>
                          </td>
                        )}
                      </tr>
                    ))}
                    {customers.length === 0 && <tr><td colSpan={isAdmin ? 8 : 7}><div className="empty-state">{customerSearch ? 'Không tìm thấy khách hàng phù hợp.' : 'Chưa có khách hàng.'}</div></td></tr>}
                  </tbody>
                </table>
              </div>
              <div className="customer-pagination">
                <span>Hiển thị {customerTotal === 0 ? 0 : customerSkip + 1}–{Math.min(customerSkip + customers.length, customerTotal)} / {customerTotal}</span>
                <div>
                  <button className="button button-light" type="button" disabled={customerSkip === 0} onClick={() => setCustomerSkip((current) => Math.max(0, current - 50))}>Trước</button>
                  <button className="button button-light" type="button" disabled={customerSkip + customers.length >= customerTotal} onClick={() => setCustomerSkip((current) => current + 50)}>Tiếp</button>
                </div>
              </div>
            </section>
          )}

          {!loading && page === 'staff' && (
            <section className="panel-card data-panel">
              <div className="section-heading data-heading">
                <div><span className="eyebrow">QUẢN TRỊ HỆ THỐNG</span><h2>Tài khoản nhân viên <span className="count-badge">{staffUsers.length}</span></h2></div>
                <button className="button button-primary" type="button" onClick={() => setStaffDialog(true)}><UserPlus size={17} /> Tạo tài khoản</button>
              </div>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>NHÂN VIÊN</th><th>TÊN ĐĂNG NHẬP</th><th>EMAIL</th><th>VAI TRÒ</th><th>TRẠNG THÁI</th>{isAdmin && <th />}</tr></thead>
                  <tbody>
                    {staffUsers.map((staffUser) => (
                      <tr key={staffUser.id}>
                        <td><strong>{staffUser.full_name}</strong></td>
                        <td><strong className="sku-text">{staffUser.username}</strong></td>
                        <td>{staffUser.email}</td>
                        <td><span className="role-pill role-pill-table">{staffUser.role?.name ?? 'Chưa phân vai trò'}</span></td>
                        <td><span className={staffUser.is_active ? 'status-badge status-active' : 'status-badge status-inactive'}>{staffUser.is_active ? 'Đang hoạt động' : 'Đã khóa'}</span></td>
                        {isAdmin && (
                          <td>
                            {staffUser.id !== user.id && (
                              <button className="icon-button danger-action" type="button" onClick={() => void deleteStaffUser(staffUser)} aria-label={`Xóa ${staffUser.username}`} title="Xóa nhân viên"><Trash2 size={16} /></button>
                            )}
                          </td>
                        )}
                      </tr>
                    ))}
                    {staffUsers.length === 0 && <tr><td colSpan={isAdmin ? 6 : 5}><div className="empty-state">Chưa có tài khoản nhân viên.</div></td></tr>}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {!loading && page === 'profile' && (
            <section className="profile-page">
              <article className="panel-card profile-identity">
                <span className="profile-avatar"><UserRound size={25} /></span>
                <span className="eyebrow">TÀI KHOẢN NHÂN VIÊN</span>
                <h2>{user.full_name || user.username}</h2>
                <span className="role-pill"><ShieldCheck size={14} />{user.role?.name ?? 'Nhân viên'}</span>
                <div className="profile-info">
                  <div><span>Tên đăng nhập</span><strong>{user.username}</strong></div>
                  <div><span>Email</span><strong>{user.email}</strong></div>
                </div>
              </article>
              <section className="panel-card password-card">
                <div className="section-heading"><div><span className="eyebrow">BẢO MẬT</span><h2>Đổi mật khẩu</h2></div><span className="password-icon"><KeyRound size={19} /></span></div>
                <p className="profile-help">Dùng mật khẩu mới dài ít nhất 6 ký tự.</p>
                <form className="password-form" onSubmit={(event) => void changePassword(event)}>
                  <label>Mật khẩu hiện tại<input autoComplete="current-password" type="password" minLength={1} required value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} /></label>
                  <label>Mật khẩu mới<input autoComplete="new-password" type="password" minLength={6} required value={newPassword} onChange={(event) => setNewPassword(event.target.value)} /></label>
                  <label>Xác nhận mật khẩu mới<input autoComplete="new-password" type="password" minLength={6} required value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} /></label>
                  <button className="button button-primary" type="submit" disabled={profileBusy}>
                    {profileBusy && <LoaderCircle className="spin" size={16} />}
                    Cập nhật mật khẩu
                  </button>
                </form>
              </section>
            </section>
          )}

          {!loading && page === 'products' && (
            <section className="panel-card data-panel">
              <div className="section-heading data-heading">
                <div><span className="eyebrow">KHO HÀNG</span><h2>Danh sách sản phẩm <span className="count-badge">{products.length}</span></h2></div>
                <div className="data-actions">
                  <label className="search-field"><Search size={17} /><input placeholder="Tìm tên, SKU, mã vạch..." value={search} onChange={(event) => setSearch(event.target.value)} /></label>
                  <button className="button button-primary" onClick={() => setProductDialog(null)}><Plus size={17} /> Thêm sản phẩm</button>
                </div>
              </div>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>SẢN PHẨM</th><th>SKU / MÃ VẠCH</th><th>DANH MỤC</th><th>GIÁ VỐN</th><th>GIÁ BÁN</th><th>TRẠNG THÁI</th><th /></tr></thead>
                  <tbody>
                    {filteredProducts.map((product) => (
                      <tr key={product.id}>
                        <td><div className="product-cell"><span className="product-thumb"><Package size={17} /></span><span><strong>{product.name}</strong><small>{product.unit_of_measure}</small></span></div></td>
                        <td><strong className="sku-text">{product.sku}</strong><small className="table-subtext">{product.barcode || '—'}</small></td>
                        <td>{product.category?.name ?? 'Chưa phân loại'}</td>
                        <td>{formatCurrency(product.cost_price)}</td>
                        <td className="price-cell">{formatCurrency(product.selling_price)}</td>
                        <td><span className={product.is_active ? 'status-badge status-active' : 'status-badge status-inactive'}>{product.is_active ? 'Đang bán' : 'Tạm ngừng'}</span></td>
                        <td><div className="row-actions">
                          <button className="icon-button" onClick={() => setProductDialog(product)} aria-label={`Sửa ${product.name}`} title="Sửa"><Pencil size={16} /></button>
                          <button className="icon-button danger-action" onClick={() => void deleteProduct(product)} aria-label={`Ngừng bán ${product.name}`} title="Ngừng bán"><Trash2 size={16} /></button>
                        </div></td>
                      </tr>
                    ))}
                    {filteredProducts.length === 0 && <tr><td colSpan={7}><div className="empty-state">{search ? 'Không tìm thấy sản phẩm phù hợp.' : 'Chưa có sản phẩm. Hãy tạo sản phẩm đầu tiên.'}</div></td></tr>}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {!loading && page === 'categories' && (
            <section className="panel-card data-panel">
              <div className="section-heading data-heading">
                <div><span className="eyebrow">PHÂN LOẠI HÀNG HÓA</span><h2>Danh mục sản phẩm <span className="count-badge">{categories.length}</span></h2></div>
                <button className="button button-primary" onClick={() => setCategoryDialog(null)}><Plus size={17} /> Thêm danh mục</button>
              </div>
              <div className="category-grid">
                {categories.map((category) => (
                  <article className="category-card" key={category.id}>
                    <div className="category-card-top">
                      <span className="category-icon"><Tag size={19} /></span>
                      <div className="row-actions">
                        <button className="icon-button" onClick={() => setCategoryDialog(category)} aria-label={`Sửa ${category.name}`} title="Sửa"><Pencil size={16} /></button>
                        {isAdmin && <button className="icon-button danger-action" type="button" onClick={() => void deleteCategory(category)} aria-label={`Xóa ${category.name}`} title="Xóa danh mục"><Trash2 size={16} /></button>}
                      </div>
                    </div>
                    <h3>{category.name}</h3>
                    <p>{category.description || 'Chưa có mô tả cho danh mục này.'}</p>
                    <span className={category.is_active ? 'status-badge status-active' : 'status-badge status-inactive'}>{category.is_active ? 'Đang hoạt động' : 'Đã tắt'}</span>
                  </article>
                ))}
                {categories.length === 0 && <div className="empty-state">Chưa có danh mục nào.</div>}
              </div>
            </section>
          )}
        </div>
        <footer className="app-footer"><span>RETAILCORE</span><span>Enterprise Retail Intelligence · API v1</span></footer>
      </main>

      {productDialog !== undefined && <ProductDialog product={productDialog} categories={categories} onClose={() => setProductDialog(undefined)} onSave={saveProduct} />}
      {categoryDialog !== undefined && <CategoryDialog category={categoryDialog} onClose={() => setCategoryDialog(undefined)} onSave={saveCategory} />}
      {staffDialog && <StaffDialog roles={staffRoles} onClose={() => setStaffDialog(false)} onSave={createStaff} />}
      {stockProduct && <StockDialog product={stockProduct} records={stockRecords} loading={stockLoading} onClose={() => setStockProduct(null)} />}
      {adjustDialog && (
        <StockAdjustDialog
          products={products}
          locations={locations}
          onClose={() => setAdjustDialog(false)}
          onSaved={(msg) => {
            setAdjustDialog(false);
            setNotice(msg);
            setReloadKey((k) => k + 1);
          }}
        />
      )}
      {customerDialog && (
        <CustomerCreateDialog
          initialPhone={page === 'pos' ? posCustomerPhone.trim() : ''}
          onClose={() => setCustomerDialog(false)}
          onSaved={(msg, created) => {
            setCustomerDialog(false);
            setNotice(msg);
            if (page === 'pos' && created) {
              setPosMatchedCustomer(created);
              setPosCustomerPhone(created.phone || posCustomerPhone);
              setPosCustomerNotFound(false);
            }
            setReloadKey((k) => k + 1);
          }}
        />
      )}
    </div>
  );
}
