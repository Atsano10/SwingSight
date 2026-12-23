import { FcGoogle } from 'react-icons/fc'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'

export default function SignUp(){
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [confirmPassword, setConPass] = useState('')
    const navigate = useNavigate()

    async function handleSignUp(e){
        e.preventDefault()
        if (password !== confirmPassword) {
            alert("Passwords do not match.")
            return
        }
        const {data, error} = await supabase.auth.signUp({email, password})
        if (error) {
            alert(error.message)
        } else if (!data.session) {
            // Supabase email confirmation is on: no session until the link is clicked.
            alert("Check your email to confirm your account, then log in.")
            navigate('/login')
        } else {
            navigate('/signals')
        }
    }

    async function handleGoogleLogin() {
        await supabase.auth.signInWithOAuth({ provider: 'google' })
    }

    return(
        <div className='loginWrapper'>
            <div className='logInPanel'>
                <div className='infoPanel'>
                    <div className='loginBrand'>SwingSight</div>
                    <h1>Analyze swing trades.</h1>
                    <p className='loginTagline'>Scan your watchlist for swing trade setups using moving average crossovers and pullback detection.</p>
                </div>
                <form className='formPanel' onSubmit={handleSignUp}>
                    <div className='welcomeHeading'>Get Started</div>
                    <div className='formContainer'>
                        <p className='formSubtitle'>Create your account</p>
                        <div className='inputGroup'>
                            <label className='inputLabel' htmlFor='email'>Email</label>
                            <input className='inputField' type="email" id='email' placeholder="your@email.com" value = {email}
                            onChange = {(e) => setEmail(e.target.value)} required/>
                        </div>
                        <div className='inputGroup'>
                            <label className='inputLabel' htmlFor="password">Password</label>
                            <input className='inputField' type="password" id="password" placeholder="Your password" value = {password}
                            onChange = {(e) => setPassword(e.target.value)} required/>
                        </div>
                        <div className='inputGroup'>
                            <label className='inputLabel' htmlFor="confirmPassword">Confirm Password</label>
                            <input className='inputField' type="password" id="confirmPassword" placeholder="Repeat your password" value = {confirmPassword}
                            onChange = {(e) => setConPass(e.target.value)} required/>
                        </div>
                    </div>
                    <button className='mainButton' type='submit'>Sign Up</button>
                    <div className="breaker"><span>or</span></div>
                    <button className='subButtons' type='button' onClick = {() => navigate('/login')}>Log In</button>
                    <button className='subButtons' type='button' onClick={handleGoogleLogin} ><FcGoogle size={18} /></button>
                </form>
            </div>
        </div>
    )
}
