import { useState } from 'react'
import axios from 'axios'
import './App.css'

function App() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState([])
  const [error, setError] = useState(null)

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError(null)
    setResults([])

    try {
      // Use the python backend API (LangGraph on 8001)
      const response = await axios.post('http://localhost:8001/search', {
        query: query
      })

      const responseData = response.data

      if (responseData.success && responseData.data) {
        // Parse the data structure
        let products = []
        if (Array.isArray(responseData.data)) {
          products = responseData.data
        } else if (responseData.data.products) {
          products = responseData.data.products
        }

        // Flatten data for table view
        const flattenedRows = []

        products.forEach(product => {
          if (product.sku_list && Array.isArray(product.sku_list)) {
            product.sku_list.forEach(sku => {
              flattenedRows.push({
                productId: product.product_id || '-',
                title: product.title || 'Unknown Product',
                description: product.description || '',
                skuId: sku.sku_id || '-',
                price: sku.price || 0,
                shipping: sku.shipping_cost || 0,
                size: sku.attributes?.size || sku.size || '-',
                fit: sku.attributes?.fit || sku.fit || '-',
                stock: sku.stock_status || 'unknown'
              })
            })
          }
        })

        if (flattenedRows.length === 0 && products.length > 0) {
          // Fallback if no sku_list found but products found
          products.forEach(product => {
            flattenedRows.push({
              productId: product.product_id,
              title: product.title,
              description: product.description,
              skuId: 'N/A',
              price: product.price || 0,
              shipping: 'N/A',
              size: '-',
              fit: '-'
            })
          })
        }

        setResults(flattenedRows)
        if (flattenedRows.length === 0) {
          setError('No products found matching your query.')
        }
      } else {
        setError('Failed to fetch results or invalid format.')
      }

    } catch (err) {
      console.error(err)
      setError(err.response?.data?.detail || 'An error occurred while connecting to the server.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <h1>✨ Semantic Shop Search</h1>
      <p style={{ color: '#888', marginBottom: '2rem' }}>
        AI-Powered Search • Auto-Shipping Calculation • Natural Language
      </p>

      <form onSubmit={handleSearch} className="search-box">
        <input
          type="text"
          placeholder="Try: 'find oversized denim jackets for women'"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button type="submit" disabled={loading}>
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      {error && (
        <div style={{ color: '#ff6b6b', marginTop: '1rem', background: 'rgba(255,0,0,0.1)', padding: '1rem', borderRadius: '8px' }}>
          {error}
        </div>
      )}

      {loading && <div className="loading-spinner"></div>}

      {!loading && results.length > 0 && (
        <div className="results-container">
          <table>
            <thead>
              <tr>
                <th>Product ID</th>
                <th>Image/Title</th>
                <th>Description</th>
                <th>SKU ID</th>
                <th>Price</th>
                <th>Shipping</th>
                <th>Size</th>
                <th>Fit</th>
              </tr>
            </thead>
            <tbody>
              {results.map((row, index) => (
                <tr key={index}>
                  <td style={{ fontFamily: 'monospace', color: '#888' }}>{row.productId}</td>
                  <td style={{ fontWeight: '600', color: 'white' }}>{row.title}</td>
                  <td style={{ fontSize: '0.9em', color: '#aaaaaa', maxWidth: '300px' }}>
                    {row.description.length > 100
                      ? row.description.substring(0, 100) + '...'
                      : row.description}
                  </td>
                  <td style={{ fontFamily: 'monospace', fontSize: '0.9em' }}>{row.skuId}</td>
                  <td>
                    <span className="price-tag">${row.price}</span>
                  </td>
                  <td style={{ color: '#a1a1aa' }}>
                    {row.shipping ? `$${row.shipping}` : '-'}
                  </td>
                  <td>
                    {row.size !== '-' && <span className="tag" style={{ background: 'rgba(255,255,255,0.1)' }}>{row.size}</span>}
                  </td>
                  <td>
                    {row.fit !== '-' ? row.fit : <span style={{ opacity: 0.3 }}>-</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div style={{ padding: '1rem', color: '#666', fontSize: '0.9em' }}>
            Found {results.length} SKUs matching your search.
          </div>
        </div>
      )}
    </div>
  )
}

export default App
